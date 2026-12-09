//! One fresh typed e-graph per request, with a reusable JSON-lines worker.
use egg::{CostFunction, Extractor, Id, Pattern, RecExpr, Rewrite, Runner, SymbolLang};
use serde_json::{json, Value};
use std::{
    cmp::Ordering,
    collections::{BTreeMap, BTreeSet},
    io::{self, BufRead, Write},
    time::{Duration, Instant},
};

#[derive(Clone, PartialEq, Eq, Debug)]
struct Term(String, Vec<Term>);

impl Term {
    fn load(expr: &RecExpr<SymbolLang>, ix: Id) -> Self {
        let node = &expr[ix];
        Self(
            node.op.to_string(),
            node.children
                .iter()
                .map(|id| Self::load(expr, *id))
                .collect(),
        )
    }
    fn text(&self) -> String {
        if self.1.is_empty() {
            return self.0.clone();
        }
        format!(
            "({} {})",
            self.0,
            self.1.iter().map(Self::text).collect::<Vec<_>>().join(" ")
        )
    }
    fn tag(&self) -> &str {
        self.0.split(':').next().unwrap()
    }
    fn width(&self) -> Option<u32> {
        self.0.split(':').nth(1)?.parse().ok()
    }
    fn constant(&self) -> Option<u128> {
        if self.tag() != "c" || !self.1.is_empty() {
            return None;
        }
        self.0.split(':').nth(2)?.parse().ok()
    }
    fn args(&self, op: &str) -> Option<(&Self, &Self)> {
        if self.tag() != op || self.1.len() != 2 {
            return None;
        }
        Some((&self.1[0], &self.1[1]))
    }
    fn strip(&self, op: &str) -> Option<&Self> {
        (self.tag() == op && self.1.len() == 1).then(|| &self.1[0])
    }
}

fn op(tag: &str, w: u32, terms: Vec<Term>) -> Term {
    Term(format!("{tag}:{w}"), terms)
}

fn shared<'a>(
    a: (&'a Term, &'a Term),
    b: (&'a Term, &'a Term),
) -> Option<(&'a Term, &'a Term, &'a Term)> {
    for (common, x) in [a, (a.1, a.0)] {
        for (other, y) in [b, (b.1, b.0)] {
            if common == other {
                return Some((common, x, y));
            }
        }
    }
    None
}

fn odd(term: &Term) -> bool {
    term.constant().is_some_and(|c| c & 1 == 1)
        || term
            .args("cat")
            .is_some_and(|(_, low)| low.constant().is_some_and(|c| c & 1 == 1))
}

fn unextended(term: &Term) -> &Term {
    term.strip("ze").unwrap_or(term)
}

fn candidates(term: &Term) -> Vec<(&'static str, Term)> {
    let mut plans = Vec::new();
    if let Some(w) = term.width() {
        if let Some((left, right)) = term.args("add") {
            if let Some((common, x, y)) = left
                .args("mul")
                .zip(right.args("mul"))
                .and_then(|(a, b)| shared(a, b))
            {
                let full = op("add", w, vec![x.clone(), y.clone()]);
                // The narrow option has its own exact signed carry proof.
                if let Some((a, b)) = x.strip("se").zip(y.strip("se")) {
                    if let Some(n) = a.width() {
                        if b.width() == Some(n) && n + 1 < w {
                            let sum = op(
                                "add",
                                n + 1,
                                vec![
                                    op("se", n + 1, vec![a.clone()]),
                                    op("se", n + 1, vec![b.clone()]),
                                ],
                            );
                            plans.push((
                                "factor_signed_carry",
                                op("mul", w, vec![op("se", w, vec![sum]), common.clone()]),
                            ));
                        }
                    }
                }
                plans.push(("factor_ring", op("mul", w, vec![full, common.clone()])));
            }
        }
    }
    if let Some((left, right)) = term.args("eq") {
        if let Some((_, p, q)) = left
            .args("add")
            .zip(right.args("add"))
            .and_then(|(a, b)| shared(a, b))
        {
            plans.push(("cancel_common_add", op("eq", 0, vec![p.clone(), q.clone()])));
            if let Some((g, x, y)) = p
                .args("mul")
                .zip(q.args("mul"))
                .and_then(|(a, b)| shared(a, b))
            {
                if odd(g) && x.width() == g.width() && y.width() == g.width() {
                    plans.push(("cancel_odd_affine", op("eq", 0, vec![x.clone(), y.clone()])));
                }
            }
        }
        if let Some((g, x, y)) = left
            .args("mul")
            .zip(right.args("mul"))
            .and_then(|(a, b)| shared(a, b))
        {
            if odd(g) && x.width() == g.width() && y.width() == g.width() {
                plans.push((
                    "cancel_odd_product",
                    op("eq", 0, vec![x.clone(), y.clone()]),
                ));
            }
        }
    }
    if let Some((delta, zero)) = term
        .args("sgt")
        .or_else(|| term.args("slt").map(|(z, d)| (d, z)))
    {
        if zero.constant() == Some(0) {
            if let Some((p, q)) = delta.args("sub") {
                if let Some(((a, a2), (b, b2))) = p.args("mul").zip(q.args("mul")) {
                    if let Some((x, y)) = a.strip("ze").zip(b.strip("ze")) {
                        if a == a2
                            && b == b2
                            && x.width() == y.width()
                            && x.width().zip(delta.width()).is_some_and(|(n, w)| w > 2 * n)
                        {
                            plans.push((
                                "cancel_square_order",
                                op("ugt", 0, vec![x.clone(), y.clone()]),
                            ));
                        }
                    }
                }
            }
        }
    }
    if let Some((p, q)) = term.args("ugt") {
        if let Some((g, a, b)) = p
            .args("mul")
            .zip(q.args("mul"))
            .and_then(|(x, y)| shared(x, y))
        {
            let (gain, x, y) = (unextended(g), unextended(a), unextended(b));
            if odd(gain)
                && x.width() == y.width()
                && x.width()
                    .zip(gain.width())
                    .zip(p.width())
                    .is_some_and(|((n, m), w)| w >= n + m)
            {
                plans.push((
                    "cancel_positive_scale",
                    op("ugt", 0, vec![x.clone(), y.clone()]),
                ));
            }
        }
    }
    plans
}

// Greedy shared-DAG extraction. Costs include each structurally identical chosen
// node once within a root, including across the bundled observable roots.
#[derive(Clone, Debug)]
struct Bag {
    key: String,
    nodes: BTreeMap<String, u64>,
    total: u64,
}
impl PartialEq for Bag {
    fn eq(&self, other: &Self) -> bool {
        (self.total, self.nodes.len(), &self.key) == (other.total, other.nodes.len(), &other.key)
    }
}
impl PartialOrd for Bag {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some((self.total, self.nodes.len(), &self.key).cmp(&(
            other.total,
            other.nodes.len(),
            &other.key,
        )))
    }
}
struct Dag;
impl CostFunction<SymbolLang> for Dag {
    type Cost = Bag;
    fn cost<C>(&mut self, enode: &SymbolLang, mut child: C) -> Bag
    where
        C: FnMut(Id) -> Bag,
    {
        let mut nodes = BTreeMap::new();
        let mut keys = Vec::new();
        for id in &enode.children {
            let c = child(*id);
            nodes.extend(c.nodes);
            keys.push(c.key);
        }
        let sym = enode.op.to_string();
        let key = if keys.is_empty() {
            sym.clone()
        } else {
            format!("({sym} {})", keys.join(" "))
        };
        let mut components = sym.split(':');
        let tag = components.next().unwrap();
        let width = components
            .next()
            .and_then(|n| n.parse::<u64>().ok())
            .unwrap_or(1);
        let weight = if tag == "mul" {
            16 + width * width
        } else {
            1 + width
        };
        nodes.insert(key.clone(), weight);
        Bag {
            key,
            total: nodes.values().sum(),
            nodes,
        }
    }
}

fn rewrite(request: &Value) -> Result<Value, String> {
    let start = Instant::now();
    let source = request["expr"].as_str().ok_or("missing expr")?;
    if source.len() > (1 << 19) {
        return Err("request too large".into());
    }
    let expr = source
        .parse::<RecExpr<SymbolLang>>()
        .map_err(|e| e.to_string())?;
    let mut proposals = Vec::new();
    let mut rules = Vec::new();
    let mut seen = BTreeSet::new();
    // Register structural rule instances for all source subterms and for
    // newly exposed subterms in generated alternatives, with a finite cap.
    let mut pending: Vec<Term> = (0..expr.as_ref().len())
        .map(|i| Term::load(&expr, Id::from(i)))
        .collect();
    while let Some(left) = pending.pop() {
        for (kind, right) in candidates(&left) {
            let lhs = left.text();
            let rhs = right.text();
            if lhs == rhs || !seen.insert((lhs.clone(), rhs.clone())) {
                continue;
            }
            let id = format!("{kind}-{}", rules.len());
            let l = lhs
                .parse::<Pattern<SymbolLang>>()
                .map_err(|e| e.to_string())?;
            let r = rhs
                .parse::<Pattern<SymbolLang>>()
                .map_err(|e| e.to_string())?;
            rules.push(Rewrite::new(id.clone(), l, r).map_err(|e| e.to_string())?);
            proposals.push(json!({"id":id,"kind":kind,"lhs":lhs,"rhs":rhs}));
            pending.push(right);
            if rules.len() > 128 {
                return Err("proposal limit".into());
            }
        }
    }
    let mut result = Runner::<SymbolLang, ()>::default()
        .with_explanations_enabled()
        .with_expr(&expr)
        .with_iter_limit(12)
        .with_node_limit(20_000)
        .with_time_limit(Duration::from_secs(2))
        .run(&rules);
    let extractor = Extractor::new(&result.egraph, Dag);
    let (cost, best) = extractor.find_best(result.roots[0]);
    let explanation = result
        .egraph
        .explain_equivalence(&expr, &best)
        .get_flat_string();
    Ok(
        json!({"result":best.to_string(),"cost":cost.total,"dag_nodes":cost.nodes.len(),
              "proposals":proposals,"explanation":explanation,
              "iterations":result.iterations.len(), "stop":format!("{:?}",result.stop_reason),
              "engine_seconds":start.elapsed().as_secs_f64()}),
    )
}

fn main() -> io::Result<()> {
    let stdin = io::stdin();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in stdin.lock().lines() {
        let line = line?;
        let response = match serde_json::from_str::<Value>(&line) {
            Ok(input) if input["cmd"] == "ping" => json!({"ok":true}),
            Ok(input) => match rewrite(&input) {
                Ok(result) => result,
                Err(error) => json!({"error":error}),
            },
            Err(error) => json!({"error":error.to_string()}),
        };
        writeln!(out, "{response}")?;
        out.flush()?;
    }
    Ok(())
}
