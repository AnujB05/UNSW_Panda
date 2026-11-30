# Triage of second outside (ChatGPT) review of the corrector (2026-11-24)

Source: ChatGPT answer to our prompt (current method, problem versions V1-V6). Treated as hypotheses, not evidence. Papers it cites that exist per title search (details NOT read by us except ECHO): ECHO arXiv 2610.16433 (read earlier), EFC "Look Back, Correct Forward" arXiv 2610.22872, ELF "Lightweight Online Adaption for TSFM Forecasts" (ICML 2025, arXiv 2502.12920), delta-Adapter "The Forecast After the Forecast" (ICLR 2026, arXiv 2601.20280). Their claimed content is [UNVERIFIED] until we read them.

## Reviewer's main claims and our assessment
1. Reframe: "when does a frozen forecaster contain information beyond the context, and can a small rule exploit it" instead of a universal corrector. Agree (medium-high): matches BL ~ LIN and in-domain E ~ LIN.
2. 0.53 vs 0.90 is overfitting, not a capacity or objective problem. Agree it is overfitting evidence; cause (small effective sample vs overlap vs mismatch) not isolated. Medium.
3. "Model-specific residual statistics" ranked high for the ETT failure. Disagree on the cause: train and test are both Panda, so backbone mismatch cannot explain the Panda->Panda failure. It matters only for the model-agnostic claim. Low confidence as a cause of ETT failure; high that the model-agnostic claim is untested.
4. Normalisation "does not give scale invariance". Unclear: V4 subtracts the last value, but window statistics normalisation exists upstream (the ClipBank problem arose from near-constant windows), so check before accepting.
5. Stop: larger V4, more EDM variants, more noise mixtures, more synthetic systems. Agree; consistent with our chaotic null results.
6. Add: nonlinear K4 diagnostic with shuffled-forecast control; sample-efficiency curve; teacher-forced vs free-running split; spectral ridge (ECHO RecentE-style) baseline; convex stacking Panda/LIN/E with abstention; causal online residual feedback (EFC/ELF); cross-backbone matrix (Panda/Chronos/baselines); block bootstrap, >=3 seeds, non-overlapping windows.

## Tension with the project aim
Stacking and online ridge are forecast combination and move the question from "can Panda be made general" to "can anything be combined cheaply". They are valid controls and a possible fallback result, but a win by LIN/E-based stacking says nothing about Panda's value. Panda's value is tested by K4 and a shuffled-forecast control.

## Practical caveat on "causal online feedback"
For a single-origin 96-720 step forecast there is no matured error feedback beyond the context; it would have to come from backtesting Panda inside the context, so its lookback is shorter than the target horizon. Not equivalent to ECHO RecentE's rolling deployment. Medium confidence this weakens the idea for our protocol.

## Queue (after CP2 readout; pre-state read-outs before running)
Q-a nonlinear K4 + shuffled-Panda; Q-b spectral ridge residual; Q-c convex stack Panda/LIN/E; Q-d teacher-forced vs free-running split; Q-e cross-backbone with Chronos (needs Chronos cache); statistics upgrade (block bootstrap, 3 seeds).
