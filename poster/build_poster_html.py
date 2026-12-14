#!/usr/bin/env python3
"""Build self-contained 36x48in PORTRAIT IEEE conference poster HTML."""

from pathlib import Path
import base64

HERE = Path(__file__).resolve().parent
FIG1_B64 = base64.b64encode((HERE / "figures" / "fig1_architecture.svg").read_bytes()).decode("ascii")
FIG2_B64 = base64.b64encode((HERE / "figures" / "fig2_results.svg").read_bytes()).decode("ascii")

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Proof-Carrying Word-Level E-Graph Rewriting for Formal RTL Verification</title>
<style>
  @page {{
    size: 36in 48in;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
  }}
  html, body {{
    width: 36in;
    height: 48in;
    margin: 0;
    padding: 0;
    overflow: hidden;
    background: #E9EEF5;
    color: #111827;
    font-family: "Times New Roman", "Times", "Nimbus Roman", serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
    display: flex;
    flex-direction: column;
  }}

  /* ==================== IEEE / COLUMBIA TOP BANNER ==================== */
  .banner {{
    width: 36in;
    height: 4.10in;
    flex: 0 0 4.10in;
    background: #0C1F3F;
    border-bottom: 0.10in solid #6CACE4;
    padding: 0.30in 0.42in 0.26in 0.42in;
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #FFFFFF;
  }}
  .banner-left {{
    max-width: 27.35in;
  }}
  .poster-title {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 51pt;
    font-weight: 700;
    letter-spacing: -0.3pt;
    line-height: 1.07;
    margin: 0 0 0.10in 0;
    color: #FFFFFF;
  }}
  .poster-subtitle {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 24.5pt;
    font-style: italic;
    font-weight: 400;
    color: #D2E6FA;
    margin: 0 0 0.14in 0;
    line-height: 1.15;
  }}
  .poster-authors {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 22.5pt;
    font-weight: 700;
    color: #FFFFFF;
    margin: 0 0 0.05in 0;
  }}
  .poster-affil {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 19pt;
    font-weight: 400;
    color: #BDD6F0;
    margin: 0;
  }}
  .banner-right {{
    width: 7.45in;
    border: 2.2pt solid #6CACE4;
    background: #132C54;
    padding: 0.18in 0.22in;
    text-align: right;
    font-family: "Times New Roman", "Times", serif;
  }}
  .uni-name {{
    font-size: 21pt;
    font-weight: 700;
    letter-spacing: 1.0pt;
    color: #FFFFFF;
    text-transform: uppercase;
    margin-bottom: 0.04in;
  }}
  .course-tag {{
    font-size: 17.5pt;
    font-weight: 700;
    color: #8CC5F8;
    margin-bottom: 0.07in;
  }}
  .artifact-meta {{
    font-family: "Courier New", "Menlo", monospace;
    font-size: 13.5pt;
    font-weight: 700;
    color: #E2EEF9;
    line-height: 1.32;
  }}

  /* ==================== HIGH-DENSITY PORTRAIT CANVAS ==================== */
  .canvas {{
    width: 36in;
    height: 43.28in;
    flex: 0 0 43.28in;
    padding: 0.24in 0.28in 0.24in 0.28in;
    display: flex;
    flex-direction: column;
    gap: 0.22in;
  }}
  .row-2col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: 0.24in;
    align-items: stretch;
  }}
  .row-bottom {{
    display: grid;
    grid-template-columns: 1.18fr 0.82fr;
    column-gap: 0.24in;
    align-items: stretch;
    flex: 1 1 auto;
  }}

  /* ==================== IEEE CONFERENCE BLOCKS ==================== */
  .block {{
    background: #FFFFFF;
    border: 1.6pt solid #AEBAC8;
    display: flex;
    flex-direction: column;
  }}
  .block-hdr {{
    background: #0F2547;
    color: #FFFFFF;
    font-family: "Times New Roman", "Times", serif;
    font-size: 23.5pt;
    font-weight: 700;
    font-variant: small-caps;
    letter-spacing: 0.4pt;
    padding: 0.11in 0.20in;
    border-bottom: 3.2pt solid #6CACE4;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }}
  .block-hdr .tag {{
    font-family: "Courier New", "Menlo", monospace;
    font-variant: normal;
    font-size: 13.5pt;
    font-weight: 700;
    color: #CFE4F7;
    letter-spacing: 0.5pt;
  }}
  .block-body {{
    padding: 0.15in 0.20in 0.16in 0.20in;
    font-size: 19.6pt;
    line-height: 1.315;
    color: #111827;
    flex: 1 1 auto;
  }}

  p {{
    margin: 0 0 0.10in 0;
    text-align: justify;
  }}
  p:last-child {{
    margin-bottom: 0;
  }}
  ul, ol {{
    margin: 0.05in 0 0.10in 0;
    padding-left: 0.28in;
  }}
  li {{
    margin-bottom: 0.065in;
    text-align: justify;
  }}
  li:last-child {{
    margin-bottom: 0;
  }}
  strong {{
    color: #0C1F3F;
  }}
  code {{
    font-family: "Courier New", "Menlo", monospace;
    font-size: 16.5pt;
    font-weight: 700;
    background: #F1F5F9;
    padding: 1pt 4pt;
    color: #0C1F3F;
  }}

  /* IEEE Italic / Bold Subheadings (A., B., C.) */
  .subhdr {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 20.2pt;
    font-weight: 700;
    font-style: italic;
    color: #0F2547;
    margin: 0.11in 0 0.06in 0;
    border-bottom: 1.2pt solid #CBD5E1;
    padding-bottom: 0.02in;
  }}
  .subhdr:first-child {{
    margin-top: 0;
  }}

  /* Callout Boxes */
  .callout {{
    background: #F1F6FC;
    border-left: 5pt solid #1B4988;
    border-top: 1pt solid #C3D6EC;
    border-right: 1pt solid #C3D6EC;
    border-bottom: 1pt solid #C3D6EC;
    padding: 0.11in 0.16in;
    margin: 0.09in 0 0 0;
    font-size: 18.6pt;
    line-height: 1.30;
  }}
  .callout-warn {{
    background: #FDF7F3;
    border-left: 5pt solid #A8382B;
    border-top: 1pt solid #E5C8BE;
    border-right: 1pt solid #E5C8BE;
    border-bottom: 1pt solid #E5C8BE;
    padding: 0.11in 0.16in;
    margin: 0.09in 0 0 0;
    font-size: 18.4pt;
    line-height: 1.29;
  }}

  /* Equations */
  .eq-box {{
    background: #F8FAFC;
    border: 1.1pt solid #CBD5E1;
    padding: 0.09in 0.14in;
    margin: 0.08in 0;
    text-align: center;
    font-family: "Times New Roman", "Times", serif;
    font-size: 19.4pt;
    color: #0F172A;
  }}

  /* IEEE booktabs Tables */
  table.booktabs {{
    width: 100%;
    border-collapse: collapse;
    margin: 0.065in 0 0.075in 0;
    font-family: "Times New Roman", "Times", serif;
    font-size: 17.2pt;
    font-variant-numeric: tabular-nums;
  }}
  table.booktabs thead tr {{
    border-top: 2.4pt solid #0C1F3F;
    border-bottom: 1.5pt solid #1E293B;
    background: #F4F7FB;
  }}
  table.booktabs th {{
    padding: 0.065in 0.07in;
    font-weight: 700;
    color: #0C1F3F;
    text-align: left;
    line-height: 1.18;
  }}
  table.booktabs td {{
    padding: 0.060in 0.07in;
    border-bottom: 0.75pt solid #DCE4EE;
    vertical-align: top;
    line-height: 1.22;
    color: #111827;
  }}
  table.booktabs tbody tr:last-child td {{
    border-bottom: 2.4pt solid #0C1F3F;
  }}
  table.booktabs th.num, table.booktabs td.num {{
    text-align: right;
    white-space: nowrap;
  }}
  table.booktabs th.ctr, table.booktabs td.ctr {{
    text-align: center;
  }}
  tr.highlight-row td {{
    background: #ECF4FE;
  }}
  .to-cell {{
    color: #991B1B;
    font-weight: 700;
  }}
  .win-cell {{
    color: #0C1F3F;
    font-weight: 700;
  }}
  .teal-cell {{
    color: #005F63;
    font-weight: 700;
  }}

  /* Sub-grids & RTL Code Boxes */
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.15in;
    margin-top: 0.07in;
  }}
  .eval-split {{
    display: grid;
    grid-template-columns: 0.96fr 1.04fr;
    gap: 0.22in;
  }}
  .rtl-card {{
    background: #F8FAFC;
    border: 1.1pt solid #C4D0DEC0;
    border-color: #C2CEDB;
    padding: 0.10in 0.13in;
    font-size: 17.4pt;
    line-height: 1.27;
  }}
  .rtl-card ul {{
    margin: 0.04in 0 0 0;
    padding-left: 0.24in;
  }}
  .rtl-card li {{
    margin-bottom: 0.055in;
  }}
  .rtl-title {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 17.4pt;
    font-weight: 700;
    color: #0C1F3F;
    margin-bottom: 0.05in;
    border-bottom: 1pt solid #D5E0EC;
    padding-bottom: 0.02in;
  }}
  pre.rtl {{
    margin: 0;
    font-family: "Courier New", "Menlo", monospace;
    font-size: 14.3pt;
    font-weight: 700;
    line-height: 1.28;
    color: #111827;
    white-space: pre-wrap;
  }}

  /* Vector Figure Containers */
  .fig-wrap {{
    margin: 0.04in 0 0.08in 0;
    text-align: center;
  }}
  .fig-wrap img {{
    width: 100%;
    height: auto;
    display: block;
    border: 1pt solid #CBD5E1;
    background: #FFFFFF;
    padding: 0.02in;
  }}
  .fig-cap {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 16.0pt;
    color: #1E293B;
    text-align: justify;
    margin-top: 0.05in;
    line-height: 1.24;
  }}

  .footnote {{
    font-family: "Times New Roman", "Times", serif;
    font-size: 16.0pt;
    color: #1E293B;
    line-height: 1.25;
    margin-top: 0.06in;
  }}
  .refs {{
    font-size: 15.8pt;
    line-height: 1.25;
    color: #1E293B;
    margin: 0.04in 0 0 0;
    padding-left: 0.28in;
  }}
  .refs li {{
    margin-bottom: 0.045in;
  }}

  /* ==================== BOTTOM IEEE FOOTER ==================== */
  .footer {{
    width: 36in;
    height: 0.62in;
    flex: 0 0 0.62in;
    background: #0C1F3F;
    border-top: 3.2pt solid #6CACE4;
    padding: 0 0.42in;
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #E2EEF9;
    font-family: "Times New Roman", "Times", serif;
    font-size: 16.5pt;
  }}
  .footer strong {{
    color: #FFFFFF;
  }}
  .footer code {{
    background: #173663;
    color: #FFFFFF;
    font-size: 14.8pt;
    padding: 2pt 7pt;
  }}
</style>
</head>
<body>

<!-- ==================== HEADER BANNER ==================== -->
<header class="banner">
  <div class="banner-left">
    <h1 class="poster-title">Proof-Carrying Word-Level E-Graph Rewriting for Formal RTL Verification</h1>
    <div class="poster-subtitle">From Control-Plane Raw Ceilings to Unbounded Datapath Proofs via Certified Nonlinear Predicate Elimination</div>
    <p class="poster-authors">Chiyu Chen (cc5583) &nbsp;&middot;&nbsp; Mingyuan Zheng (mz3143) &nbsp;&middot;&nbsp; Yiwen Chen (yc4653)</p>
    <p class="poster-affil">Department of Computer Science, Columbia University &nbsp;|&nbsp; COMS 6998: AI-Native Computing (Fall 2026 &mdash; Group B5)</p>
  </div>
  <div class="banner-right">
    <div class="uni-name">Columbia University</div>
    <div class="course-tag">IEEE / COMS 6998 Poster</div>
    <div class="artifact-meta">
      M4 Engine: 11698f2fe<br>
      RTL Rewriter: 9b40775ca<br>
      Yosys 0.70+ &middot; Z3 5.1.0 &middot; egg 0.11
    </div>
  </div>
</header>

<!-- ==================== PORTRAIT MAIN CANVAS ==================== -->
<main class="canvas">

  <!-- ==================== ROW 1: MOTIVATION & ACADEMIC BACKGROUND ==================== -->
  <div class="row-2col">

    <!-- Section I: Motivation -->
    <article class="block">
      <div class="block-hdr">
        <span>I. Motivation &amp; Empirical Diagnosis (M1&ndash;M4)</span>
        <span class="tag">MOTIVATION</span>
      </div>
      <div class="block-body">
        <p>
          Across four milestones evaluating tool-in-the-loop E-graph reasoning for RTL verification (264 archived property-revision obligations, 18,160 simulation snapshots, and 18 live <code>gpt-6.1-sol</code> trials), we established a sharp structural divide between <strong>control-plane logic</strong> and <strong>word-level arithmetic datapaths</strong>:
        </p>
        <ul>
          <li><strong>The Control-Plane Raw Ceiling (M1&ndash;M4):</strong> On control-centric IPs (Arbiter, Controller, SPI, I&sup2;C, 16&times;16 AXI FIFO, Frame Length Adjuster), bit-vector SMT (<code>QF_BV</code>) resolves monitor equivalence in <strong>60&ndash;350 ms</strong>, ordinary UNSAT-core minimization matches E-graph query counts, and unaided <code>gpt-6.1-sol</code> qualifies <strong>6/6</strong> monitor revisions on the first attempt. Negligible wall-clock or Pass@1 headroom exists over raw baselines.</li>
          <li><strong>The Datapath Bit-Blasting Wall:</strong> When synthesizable RTL embeds 16- to 32-bit multipliers (<code>$mul</code>), symmetric FIR taps, modular ring addressing, or quadratically gated FSM predicates, <code>yosys-smtbmc</code> bit-blasts word-level operators into intractable CNF/BV clauses&mdash;timing out (<strong>&gt; 12 s</strong>) on both bounded model checking (BMC) and unbounded <i>k</i>-induction.</li>
        </ul>
        <div class="callout">
          <strong>Research Question:</strong> Can word-level E-graph analysis automatically rewrite synthesizable RTL <i>D</i><sub>raw</sub> into a strictly cycle-accurate, independently certified surrogate <i>D</i><sub>verif</sub> that unlocks fast <em>unbounded</em> formal verification where classical synthesis and global equivalence checking time out?
        </div>
      </div>
    </article>

    <!-- Section II: Academic Background -->
    <article class="block">
      <div class="block-hdr">
        <span>II. Academic Background &amp; Formal Trust Gap</span>
        <span class="tag">BACKGROUND</span>
      </div>
      <div class="block-body">
        <table class="booktabs">
          <thead>
            <tr>
              <th style="width:31%;">Prior Research Thread</th>
              <th style="width:24%;">Primary Target</th>
              <th style="width:45%;">Limitation for Formal RTL Property Verification</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>PPA Datapath E-Graphs</strong><br><i>ROVER</i> [3], <i>ASPEN</i> [4], <i>e-boost</i> [5]</td>
              <td>ASIC area, delay &amp; power</td>
              <td>Cost models optimize physical gates rather than SMT clause complexity; emit no standalone formal proof certificates.</td>
            </tr>
            <tr>
              <td><strong>Word-Level Equivalence</strong><br><i>Coward et al.</i> [1], <i>Colored</i> [6]</td>
              <td>Fixed miter (<i>D</i><sub>1</sub> &equiv; <i>D</i><sub>2</sub>)</td>
              <td>Discharges a single two-circuit miter rather than synthesizing cycle-locked RTL surrogates for temporal properties <i>P</i>.</td>
            </tr>
            <tr>
              <td><strong>Classical RTL Synthesis</strong><br>Yosys <code>opt -full</code>, <code>alumacc</code>+ABC</td>
              <td>Local cell folding &amp; AIGs</td>
              <td>Lowers constant products effectively, but cannot factor variable multipliers, lift carry pre-adders, or cancel modular ring units.</td>
            </tr>
          </tbody>
        </table>
        <div class="callout-warn">
          <strong>The Formal Trust Gap:</strong> Substituting <i>D</i><sub>verif</sub> &#8872; <i>P</i> for <i>D</i><sub>raw</sub> &#8872; <i>P</i> is sound only if cycle equivalence <i>D</i><sub>raw</sub> &equiv;<sub>cycle</sub> <i>D</i><sub>verif</sub> is certified. Yet on wide arithmetic RTL, <strong>a monolithic global miter (<i>D</i><sub>raw</sub> &equiv; <i>D</i><sub>verif</sub>) times out under the exact same bit-blasting bottleneck</strong>. Bridging this gap requires decomposing equivalence into small, exact-width local SMT obligations strictly isolated from untrusted E-graph search.
        </div>
      </div>
    </article>

  </div>

  <!-- ==================== ROW 2: METHODOLOGY & IMPLEMENTATION ==================== -->
  <div class="row-2col">

    <!-- Section III: Methodology -->
    <article class="block">
      <div class="block-hdr">
        <span>III. Methodology: Cycle-Locked Proof-Carrying Rewriting</span>
        <span class="tag">METHODOLOGY</span>
      </div>
      <div class="block-body">
        <div class="subhdr">A. Cycle-Locked State-Cut Invariant (Zero Sequential Retiming)</div>
        <p>
          We lock the module port ABI, positive clock edge, synchronous reset <i>R</i>, and state register map <i>S</i> = (<i>r</i><sub>1</sub>, &hellip;, <i>r<sub>m</sub></i>). Only combinational next-state cones &delta;<sub><i>i</i></sub>(<i>S, I</i>) and outputs &lambda;<sub><i>j</i></sub>(<i>S, I</i>) are lifted into an explicitly width- and sign-tagged bit-vector IR (<b>BV</b><sub><i>w</i></sub>). Proving at every cut:
        </p>
        <div class="eq-box">
          &forall;<i>i</i>: &nbsp; <i>R</i> &rArr; (&delta;<sub><i>i</i></sub><sup>raw</sup> = <b>0</b> &and; &delta;<sub><i>i</i></sub><sup>verif</sup> = <b>0</b>), &emsp; &delta;<sub><i>i</i></sub><sup>raw</sup>(<i>S, I</i>) = &delta;<sub><i>i</i></sub><sup>verif</sup>(<i>S, I</i>), &emsp; &forall;<i>j</i>: &nbsp; &lambda;<sub><i>j</i></sub><sup>raw</sup>(<i>S, I</i>) = &lambda;<sub><i>j</i></sub><sup>verif</sup>(<i>S, I</i>)
        </div>
        <p>
          inductively establishes post-reset two-state trace equivalence <i>D</i><sub>raw</sub> &equiv;<sub>cycle</sub> <i>D</i><sub>verif</sub>, transferring any bounded or unbounded safety proof <i>D</i><sub>verif</sub> &#8872; <i>P</i> &rArr; <i>D</i><sub>raw</sub> &#8872; <i>P</i>.
        </p>

        <div class="subhdr">B. Shared-DAG Verification Cost &amp; Guarded RTL Transformations</div>
        <p>
          Extraction minimizes deduplicated DAG operator weight across bundled roots: <code>c(mul_w) = 16 + w&sup2;</code> vs. <code>c(op_w) = 1 + w</code> (<code>op &ne; mul</code>), subject to exact bit-width guards:
        </p>
        <div class="two-col">
          <div class="rtl-card">
            <div class="rtl-title">1) Odd-Stride Ring Unit Cancel (<code>alias</code>)</div>
            <pre class="rtl">// Raw (2x W-bit muls in FSM cone):
stride = {{stride_hi, 1'b1}}; // odd in Z_(2^W)
hit = (base+src*stride == base+dst*stride);
// Certified Rewrite (0 multipliers):
hit = (src == dst); // W-bit LSB lemmas</pre>
          </div>
          <div class="rtl-card">
            <div class="rtl-title">2) Carry Pre-Add &amp; Monotonic Order</div>
            <pre class="rtl">// Signed FIR (6->3 muls, W+1 carry lift):
s_k = ($signed({{x_i[W-1],x_i}})
     + $signed({{x_j[W-1],x_j}})) * c_k;
// Non-wrapping order (2->0 muls, K>=2W+1):
(ze_K(a)*ze_K(a) - ze_K(b)*ze_K(b) &gt; 0) |-&gt; a&gt;b</pre>
          </div>
        </div>

        <div class="subhdr">C. Exact-Width Local Proof Schemas Beyond Polynomial SOM</div>
        <table class="booktabs">
          <thead>
            <tr>
              <th>Rule Family</th>
              <th>Exact Guard</th>
              <th>Local Z3 CLI Proof Schema (Why Direct SOM Fails)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Carry-Preserving Lift</strong></td>
              <td><code>W+1 &lt; 2W+1</code></td>
              <td>Proves <code>se(se(x)+se(y)) == se(x)+se(y)</code> before ring factoring; SOM fails on nested <code>SignExt</code>.</td>
            </tr>
            <tr>
              <td><strong>Odd Ring Unit Cancel</strong></td>
              <td><code>lsb(s) == 1</code></td>
              <td><i>W</i> LSB preservation lemmas prove <code>s*(x&minus;y) == 0 &hArr; x == y</code> without global <code>W&times;W</code> blasting.</td>
            </tr>
            <tr>
              <td><strong>Bit-Prefix Order</strong></td>
              <td><code>K &ge; W_g+W_x</code></td>
              <td><i>W</i>-step shift-add prefix induction abstracts sub-products, avoiding wide <code>mul</code> bit-blasting.</td>
            </tr>
            <tr>
              <td><strong>Affine Ring Cancel</strong></td>
              <td><code>mod 2^W</code> group</td>
              <td>Cancels shared base offset <code>base+p == base+q &hArr; p == q</code> prior to odd-unit elimination.</td>
            </tr>
          </tbody>
        </table>
        <div class="callout">
          <strong>Checked Abstraction Invariant:</strong> Every bit-prefix VC substitutes fresh bit-vector variables for intermediate products and algebraically verifies exact inverse reconstruction before invoking Z3, keeping every local obligation linear in bit-width <i>W</i>.
        </div>
      </div>
    </article>

    <!-- Section IV: Implementation -->
    <article class="block">
      <div class="block-hdr">
        <span>IV. Implementation &amp; M4 Soundness Engine</span>
        <span class="tag">IMPLEMENTATION</span>
      </div>
      <div class="block-body">
        <div class="fig-wrap">
          <img src="data:image/svg+xml;base64,{FIG1_B64}" alt="System Architecture">
          <div class="fig-cap">
            <strong>Fig. 1.</strong> Partitioned proof-carrying RTL rewriting pipeline. Speculative derivations from the persistent Rust <code>egg</code> worker carry zero trust; emission and verification are gated by exact-width local Z3 VCs and out-of-process Yosys + Z3 CLI replay.
          </div>
        </div>

        <div class="two-col">
          <div class="rtl-card">
            <div class="rtl-title">Automated RTL Toolchain (<code>9b40775ca</code>)</div>
            <ul>
              <li><strong>Yosys RTLIL Frontend:</strong> Extracts exact port signedness and <code>$dff</code> state cuts via JSON with zero module-name hardcoding.</li>
              <li><strong>Exact-Width VC Generator:</strong> Emits unsimplified <code>QF_BV</code> SMT-LIB obligations; explicitly rejects literal <code>(assert false)</code> shortcuts.</li>
              <li><strong>Emitter &amp; Standalone Auditor:</strong> Synthesizes shared-wire <code>D_verif.sv</code>; <code>replay_checker.py</code> re-elaborates both RTLs in a fresh process and checks SHA-256 query parity.</li>
            </ul>
          </div>
          <div class="rtl-card">
            <div class="rtl-title">M4 Engine Foundations (<code>11698f2fe</code>)</div>
            <ul>
              <li><strong>Demand-Driven Certification:</strong> Certifies only extracted proof edges, cutting cold typed SMT checks <strong>399 &rarr; 2 (&minus;99.5%)</strong> on <code>portfolio-09</code> and fact checks <strong>476 &rarr; 26 (&minus;94.5%)</strong> on the 224-request matrix.</li>
              <li><strong>Persistent Rust Worker:</strong> Removes per-process <code>quanta</code> TSC calibration (~200 ms), accelerating 33-call matrix execution <strong>7.38 &rarr; 0.83 s (8.88&times;)</strong> with byte-identical stores.</li>
              <li><strong>Specificity &amp; Concise LLM:</strong> Interval specificity cuts reproofs <strong>5 &rarr; 1</strong>; concise feedback drops live <code>gpt-6.1-sol</code> token bloat from <strong>+199.5% &rarr; +1.72%</strong>.</li>
            </ul>
          </div>
        </div>
      </div>
    </article>

  </div>

  <!-- ==================== ROW 3: FULL-WIDTH EXPERIMENTAL RESULTS & ANALYSIS ==================== -->
  <article class="block">
    <div class="block-hdr">
      <span>V. Experimental Results, Four-Regime Taxonomy &amp; End-to-End Latency Analysis</span>
      <span class="tag">RESULTS &amp; ANALYSIS</span>
    </div>
    <div class="block-body">
      <div class="eval-split">

        <!-- Left Half of Section V: Four-Regime Taxonomy -->
        <div>
          <div class="subhdr">A. Gated Negative-Result Retention &amp; Four-Regime Empirical Boundary</div>
          <p>
            Pre-registered feasibility gates in <strong>Phase 1</strong> (75 trials; 2/5 passed &rarr; <strong>NO-GO</strong>) and <strong>Phase 1.5</strong> (de-biased implementation-independent specs + dual-encoding solver portfolio: incremental uninterpreted-state <code>cfg_default</code> vs. bit-vector-state <code>cfg_stbv_noincr</code>; 1/5 passed 5-state prefix &rarr; <strong>NO-GO</strong>) isolated four distinct verification regimes:
          </p>
          <table class="booktabs">
            <thead>
              <tr>
                <th style="width:25%;">Empirical Regime</th>
                <th style="width:22%;">Workloads</th>
                <th style="width:24%;">Best Classical Baseline</th>
                <th style="width:29%;">Outcome &amp; Mechanism</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>I. Control-Plane RTL</strong><br><i>M1&ndash;M4 (264 + 18 live)</i></td>
                <td>SPI, I&sup2;C, Arbiter, 16&times;16 FIFO, Frame</td>
                <td>Direct <code>QF_BV</code>: 60&ndash;350 ms;<br><code>ordinary_lazy</code> ties</td>
                <td><strong>Raw Ceiling:</strong> Live <code>gpt-6.1-sol</code> passes 6/6 on attempt 1 across all arms.</td>
              </tr>
              <tr>
                <td><strong>II. Constant Products</strong><br><i>Phase 1 (16/24/32-bit)</i></td>
                <td>Pipelined MCM<br>(&times;3, &times;7, &times;21)</td>
                <td>Yosys <code>alumacc</code>+ABC solves W32 in <strong>1.193 s</strong></td>
                <td><strong>Classical Synthesis Wins:</strong> Gate folding removes constant <code>$mul</code> cells.</td>
              </tr>
              <tr>
                <td><strong>III. Polynomial Rewrites</strong><br><i>Phase 1.5 (de-biased)</i></td>
                <td><code>(a+b)(a&minus;b)</code>, 3-mul complex, Horner</td>
                <td>Global-EC: <strong>0.10&ndash;0.49 s</strong>;<br>Z3 <code>som=True</code> closes</td>
                <td><strong>Negative Finding:</strong> Fewer <code>$mul</code> cells still TO if nonlinear products remain.</td>
              </tr>
              <tr class="highlight-row">
                <td><strong>IV. Nonlinear Removal &amp; Zero-Factor</strong></td>
                <td><code>alias</code>, <code>fir</code>, <strong>holdout <code>fir6</code></strong>, <code>scale</code>, <code>energy</code></td>
                <td>All 4 arms <strong>TO</strong> (&gt;12 s);<br>SOM-only <strong>0/5</strong></td>
                <td><strong>Breakthrough:</strong> Closes <strong>15/15</strong> W32 unbounded proofs (0.60&ndash;2.46 s FIR/alias).</td>
              </tr>
            </tbody>
          </table>
          <div class="callout">
            <strong>De-Biasing &amp; Core Synthesis Principle:</strong> Phase 1.5 proved that Yosys's default uninterpreted-state export caused false timeouts on saturating MAC (<code>TO &rarr; 0.556 s</code> under <code>-stbv --noincr</code>), and that area-oriented multiplier reductions (4&rarr;3 complex multiplies) do <em>not</em> accelerate BMC. Exponential formal speedups occur specifically when word-level algebra <strong>eliminates nonlinear operators from control predicates</strong> or <strong>exposes exact zero-factor annihilation</strong>.
          </div>
        </div>

        <!-- Right Half of Section V: W32 End-to-End Tables -->
        <div>
          <div class="subhdr">B. 32-Bit End-to-End Portfolio &amp; Closed Unbounded Proof Results</div>
          <p>
            Serial quiet-host trials on Apple Silicon macOS (Yosys <code>0.70+post</code>, Z3 <code>5.1.0</code>, Verilator <code>5.050</code>, Icarus <code>12.0</code>; 250 config trials; 3 interleaved W32 repeats, median / IQR). Baselines take the <em>fastest pass</em> across both portfolio encodings (12 s cap each). <strong>Ours</strong> charges <strong>full end-to-end wall time</strong> including unseen holdout <code>fir6</code>:
          </p>
          <table class="booktabs">
            <thead>
              <tr>
                <th>W32 Workload</th>
                <th class="ctr"><code>$mul</code></th>
                <th class="ctr">Raw/Word/ABC/EC</th>
                <th class="ctr">Base Unbd</th>
                <th class="num">Ours BMC-8 (s)</th>
                <th class="num">Ours Unbounded</th>
                <th class="num">Pure BMC</th>
                <th class="num">Speedup</th>
              </tr>
            </thead>
            <tbody>
              <tr class="highlight-row">
                <td><strong><code>alias</code></strong> (odd ring)</td>
                <td class="ctr">2&rarr;0</td>
                <td class="ctr to-cell">TO / TO / TO / TO</td>
                <td class="ctr to-cell">0/3</td>
                <td class="num win-cell">0.602 (0.11)</td>
                <td class="num win-cell">0.665 s [3/3]</td>
                <td class="num teal-cell">0.074 s</td>
                <td class="num win-cell">&ge;19.95&times;</td>
              </tr>
              <tr class="highlight-row">
                <td><strong><code>fir</code></strong> (4-tap sym.)</td>
                <td class="ctr">4&rarr;2</td>
                <td class="ctr to-cell">TO / TO / TO / TO</td>
                <td class="ctr to-cell">0/3</td>
                <td class="num win-cell">1.151 (0.05)</td>
                <td class="num win-cell">1.326 s [3/3]</td>
                <td class="num teal-cell">0.798 s</td>
                <td class="num win-cell">&ge;10.42&times;</td>
              </tr>
              <tr class="highlight-row">
                <td><strong><code>fir6</code> [Holdout]</strong></td>
                <td class="ctr">6&rarr;3</td>
                <td class="ctr to-cell">TO / TO / TO / TO</td>
                <td class="ctr to-cell">0/3</td>
                <td class="num win-cell">2.100 (0.03)</td>
                <td class="num win-cell">2.461 s [3/3]</td>
                <td class="num teal-cell">1.706 s</td>
                <td class="num win-cell">&ge;5.71&times;</td>
              </tr>
              <tr>
                <td><strong><code>scale_cmp</code></strong></td>
                <td class="ctr">2&rarr;0</td>
                <td class="ctr to-cell">TO / TO / TO / TO</td>
                <td class="ctr to-cell">0/3</td>
                <td class="num">18.702 (0.08)</td>
                <td class="num win-cell">18.767 s [3/3]</td>
                <td class="num teal-cell">0.096 s</td>
                <td class="num">0.64&times;*</td>
              </tr>
              <tr>
                <td><strong><code>energy_elim</code></strong></td>
                <td class="ctr">2&rarr;0</td>
                <td class="ctr to-cell">TO / TO / TO / TO</td>
                <td class="ctr to-cell">0/3</td>
                <td class="num">32.979 (0.05)</td>
                <td class="num win-cell">33.045 s [3/3]</td>
                <td class="num teal-cell">0.093 s</td>
                <td class="num">0.36&times;*</td>
              </tr>
            </tbody>
          </table>

          <table class="booktabs">
            <thead>
              <tr>
                <th>W32 BMC-8 Stage (s)</th>
                <th class="num">Front.</th>
                <th class="num"><code>egg</code></th>
                <th class="num">Certify</th>
                <th class="num">Replay</th>
                <th class="num">Emit</th>
                <th class="num">Yosys+BMC</th>
                <th class="num">E2E Total</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong><code>alias</code></strong></td>
                <td class="num">0.057</td>
                <td class="num">0.005</td>
                <td class="num">0.106</td>
                <td class="num">0.347</td>
                <td class="num">0.001</td>
                <td class="num">0.114</td>
                <td class="num win-cell">0.602</td>
              </tr>
              <tr>
                <td><strong><code>fir</code></strong> / <strong><code>fir6</code> [Hold]</strong></td>
                <td class="num">0.017/0.061</td>
                <td class="num">0.005</td>
                <td class="num">0.021/0.028</td>
                <td class="num">0.251/0.267</td>
                <td class="num">0.001</td>
                <td class="num">0.859/1.728</td>
                <td class="num win-cell">1.151/2.100</td>
              </tr>
              <tr>
                <td><strong><code>scale</code></strong> / <strong><code>energy</code></strong></td>
                <td class="num">0.054/0.040</td>
                <td class="num">0.005</td>
                <td class="num">8.972/16.436</td>
                <td class="num">9.571/16.329</td>
                <td class="num">0.001</td>
                <td class="num teal-cell">0.134/0.131</td>
                <td class="num">18.70/32.98</td>
              </tr>
            </tbody>
          </table>
          <p class="footnote">
            *<i>Amortization:</i> Baselines censor at 12 s (0/15 unbounded). On <code>scale_cmp</code>/<code>energy_elim</code>, <code>egg</code> takes <strong>1 ms</strong> and verifying <i>D</i><sub>verif</sub> takes <strong>0.09 s</strong>; 99.4% of time discharges bit-prefix VCs <em>twice</em> (Certify + Replay), amortizing to &lt;0.10 s across subsequent properties. Exact-cut SOM is incomplete on <strong>5/5</strong> W32 families (<code>2/4, 5/7, 5/8, 2/4, 2/4</code>).
          </p>
        </div>

      </div>

      <!-- Full-Width Vector Figure 2 -->
      <div class="fig-wrap" style="margin-top:0.10in; margin-bottom:0;">
        <img src="data:image/svg+xml;base64,{FIG2_B64}" alt="Evaluation Charts">
        <div class="fig-cap">
          <strong>Fig. 2.</strong> (a) W32 BMC-8 latency vs. 12 s baseline timeout cap (all 5 workloads close 3/3 unbounded proofs under Ours vs. 0/3 across all 4 classical arms); (b) 16/24/32-bit end-to-end scaling; (c) M4 proof-carrying engine ablations reducing cold query counts (&minus;99.5%), Rust worker overhead (8.88&times;), and live LLM prompt bloat (+199.5% &rarr; +1.72%).
        </div>
      </div>
    </div>
  </article>

  <!-- ==================== ROW 4: SOUNDNESS AUDIT, CONCLUSIONS & REFERENCES ==================== -->
  <div class="row-bottom">

    <!-- Section VI: Soundness Audit & Scope -->
    <article class="block">
      <div class="block-hdr">
        <span>VI. Independent Soundness Audit &amp; Scope Boundaries</span>
        <span class="tag">SOUNDNESS AUDIT</span>
      </div>
      <div class="block-body">
        <ul>
          <li><strong>4,974 Standalone Z3 CLI Obligations Replayed:</strong> All 25 generated designs passed fresh out-of-process Yosys re-elaboration and Z3 CLI replay (<strong>4,839</strong> local rule VCs + <strong>135</strong> emitted output/next-state VCs; <strong>100% <code>UNSAT</code></strong>, <strong>0</strong> literal <code>(assert false)</code> shortcuts).</li>
          <li><strong>Differential Simulation &amp; Formal Controls:</strong> All 15 distinct generated modules passed <code>verilator --lint-only</code> (0 warnings), <strong>3,960</strong> multi-reset Icarus cycles, <strong>30/30</strong> cover reachability checks, and <strong>30/30</strong> injected output-mutation (<code>MUTATE=1</code>) failures.</li>
          <li><strong>Explicit Scope Boundaries:</strong> Proofs cover post-reset <strong>2-state</strong> cycle equivalence under a locked register map (excluding 4-state <code>X/Z</code> propagation and retiming); domain-scoped structural rules + greedy shared-DAG extraction under Z3 <code>5.1.0</code>.</li>
        </ul>
        <table class="booktabs">
          <thead>
            <tr>
              <th>Directed Negative Control Class</th>
              <th>Injected Fault</th>
              <th class="ctr">Audit Verdict</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Width / Sign Soundness (3)</strong></td>
              <td>Truncated pre-add; signed/unsigned mix; signed square</td>
              <td class="ctr to-cell">SAT Counterexample</td>
            </tr>
            <tr>
              <td><strong>Algebraic Guard Violation (3)</strong></td>
              <td>Even modular stride; zero scale; wrapped product scale</td>
              <td class="ctr to-cell">SAT Counterexample</td>
            </tr>
            <tr>
              <td><strong>Trust &amp; Cycle ABI Tampering (4)</strong></td>
              <td>Uncertified Egg edge; flipped clk edge; lost reg; bad reset</td>
              <td class="ctr to-cell">ABI / Plan Rejected</td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>

    <!-- Section VII: Conclusions & References -->
    <article class="block">
      <div class="block-hdr">
        <span>VII. Conclusions &amp; IEEE References</span>
        <span class="tag">CONCLUSIONS</span>
      </div>
      <div class="block-body">
        <ul>
          <li><strong>Where E-Graphs Win in RTL Verification:</strong> Control-plane IPs and constant-multiplier blocks are already well-served by raw <code>QF_BV</code> and gate-level synthesis; proof-carrying word-level E-graphs deliver decisive gains specifically when eliminating wide nonlinear predicates or exposing zero-factor cancellation (<strong>15/15</strong> W32 unbounded proofs vs. <strong>0/15</strong> baselines, including unseen holdout <code>fir6</code>).</li>
          <li><strong>Low-Overhead Soundness Isolation:</strong> Demand-driven VC certification (&minus;94.5% to &minus;99.5% cold checks) and a persistent Rust worker (8.88&times;) bridge the formal trust gap without trusting E-graph search or incurring global miter bit-blasting timeouts.</li>
        </ul>
        <div class="subhdr">References</div>
        <ol class="refs">
          <li>S. Coward, E. Morini, B. Tan, T. Drane, and G. A. Constantinides, &ldquo;Datapath Verification via Word-Level E-Graph Rewriting,&rdquo; in <i>Proc. FMCAD</i>, 2023.</li>
          <li>M. Willsey et al., &ldquo;<code>egg</code>: Fast and Extensible Equality Saturation,&rdquo; <i>PACMPL (POPL)</i>, 2021.</li>
          <li>S. Coward, G. A. Constantinides, and T. Drane, &ldquo;ROVER: RTL Optimization via Verified E-Graph Rewriting,&rdquo; <i>IEEE Trans. CAD (TCAD)</i>, 2024.</li>
          <li>ASPEN Authors, &ldquo;ASPEN: LLM-Guided E-Graph Rewriting for RTL Datapath Optimization,&rdquo; 2025.</li>
          <li>e-boost Authors, &ldquo;e-boost: Boosted E-Graph Extraction with Adaptive Heuristics and Exact Solving,&rdquo; in <i>Proc. ICCAD</i>, 2025.</li>
          <li>E. Singher and S. Itzhaky, &ldquo;Colored E-Graph: Equality Reasoning with Conditions,&rdquo; <i>arXiv:2305.19203</i>, 2023.</li>
        </ol>
      </div>
    </article>

  </div>

</main>

<!-- ==================== BOTTOM IEEE CONFERENCE FOOTER ==================== -->
<footer class="footer">
  <span><strong>Columbia University &middot; COMS 6998 Poster Session</strong> (Fri, Dec 11 &middot; Mudd 825) &nbsp;|&nbsp; Group B5</span>
  <span>Reproduce: <code>bash verif_rtl_rewrite/phase2_egraph/run_phase2.sh</code></span>
  <span>36&Prime;&times;48&Prime; Portrait &middot; 15/15 W32 Unbounded Proofs &middot; 4,974 Replayed CLI VCs</span>
</footer>

</body>
</html>
"""

out_html = HERE / "poster.html"
out_html.write_text(HTML, encoding="utf-8")
print("Wrote", out_html, "bytes:", out_html.stat().st_size)
