# Method

## Setting

The ground is a grid of 250 m cells. Cell *i* is contaminated (*c<sub>i</sub>* = 1) or not. A survey of a cell reports contamination with probability *d<sub>i</sub>* if it is there (0.90 on flat ground, less on slopes) and with probability 0.03 if it is not. The old map comes in sheets, each drawn an unknown distance from where it belongs.

## What is believed

    logit P(c_i = 1) = logit( q0 + (q1 - q0) · m_i ) + u_i

*m<sub>i</sub>* says whether the map, once its sheet is moved into place, marks the cell. *q1* = 0.55 and *q0* = 0.035 are the chances of contamination on and off the map. *u* is a smooth random field for whatever the map does not explain: fields it left out, gaps, wider belts.

**Moving the sheets.** Each sheet may be out by any of 17 × 17 steps of 250 m, up to 2 km each way. A displacement's weight is its prior (Gaussian, 1 km) times the likelihood of every result on the sheet, with contamination summed out of each cell. Neighbouring results are not independent, so the likelihood is raised to the power one half. *m<sub>i</sub>* is then the average over displacements. A sheet is only assumed to have been shifted; in the test worlds sheets are also turned and belts bend, so the model is wrong on purpose.

**The smooth field.** *u* is a Matérn field written as a Gaussian Markov random field (Lindgren, Rue and Lindström, 2011). Its precision matrix is sparse, *Q = K'K* with *K = τ(κ²I + L)* and *L* the grid's Laplacian, so 10,448 cells are handled exactly, with sparse factorisation, in tens of milliseconds.

**Learning.** Given the results, each cell's likelihood is a mixture over contaminated and not. The mode of *u* is found by Newton steps with the curvature bound *p(1-p)*, which makes every step safe. Around the mode the field is approximated by a Gaussian (Laplace). Joint draws come from solving one linear system with perturbed right-hand sides (Papandreou and Yuille, 2010), 192 at a time; each draw also picks one displacement for every sheet, so doubt about the map stays in the draws.

## What to survey

Going to the likeliest cells is a good rule but a short-sighted one: a cell whose result would settle where a whole sheet belongs is worth more than its own chance of a find. Aman follows efficient nonmyopic search (Jiang et al., 2017). The worth of a cell is

    P(contaminated) + ½ · E[ rise in the finds of all remaining survey days if spent on the likeliest cells ]

The expectation is over the cell's two possible results. Each result re-weights the 192 draws, which moves the risk of every other cell. With finitely many draws, unrelated cells look slightly linked, so only the part of a change beyond two standard errors is kept. The factor ½ was chosen on the tuning worlds from 0, ½ and 1.

## Who goes where

Given each cell's worth, camp, travel times and hours in the week, choosing routes is a **team orienteering problem**. Greedy insertion by worth per extra hour gives a start. Ruin and recreate then clears a neighbourhood or two whole teams, refills with a little noise, and accepts by annealing. On 12 small cases solved to proved optimality with CP-SAT, it reached 99.9% of the best on average and 98.8% at worst. On full weeks it kept 99.2% of what the week would be worth if travel took no time.

## References

- F. Lindgren, H. Rue, J. Lindström. An explicit link between Gaussian fields and Gaussian Markov random fields: the stochastic partial differential equation approach. *JRSS B*, 2011.
- H. Rue, S. Martino, N. Chopin. Approximate Bayesian inference for latent Gaussian models. *JRSS B*, 2009.
- G. Papandreou, A. Yuille. Gaussian sampling by local perturbations. *NIPS*, 2010.
- S. Jiang et al. Efficient nonmyopic active search. *ICML*, 2017.
- I.-M. Chao, B. Golden, E. Wasil. The team orienteering problem. *EJOR*, 1996.
- G. Schrimpf et al. Record breaking optimization results using the ruin and recreate principle. *J. Computational Physics*, 2000.
- M. Dulce Rubio et al. RELand: Risk estimation of landmines via interpretable invariant risk minimization. 2023, arXiv:2311.03115.
- F. Cirillo et al. Desk-AId: Humanitarian aid desk assessment with geospatial AI for predicting landmine areas. 2024, arXiv:2405.09444.
- RestoreAI: Pattern-based risk estimation of remaining explosives. 2025, arXiv:2507.19873.
