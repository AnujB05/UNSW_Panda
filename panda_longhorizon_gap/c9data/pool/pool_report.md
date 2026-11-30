# Pool report (seed 0)

## Rules
```
{
 "max_abs_over_std": 30.0,
 "half_dmean": 0.5,
 "half_stdratio": [
  0.6,
  1.6
 ],
 "min_std_rel": 0.001,
 "chunk_lyap": [
  0.5,
  10.0
 ],
 "k_chaos": 0.5,
 "k_regular": 0.3,
 "lam_chaos": 0.02,
 "max_per_cluster": 3,
 "cluster_ratio": 2.5,
 "frac_test": 0.25,
 "frac_val": 0.15
}
```

## Counts by outcome

- ambiguous: 42
- chaotic: 91
- dropped:duplicate: 25
- regular: 1
- reject:difficulty: 1
- reject:integration: 6
- reject:nonstationary: 13
- reject:screen: 3
- reject:unbounded_or_collapsed: 2
- stress: 38

## Counts by split and class

- ('pretrain', 'chaotic'): 52
- ('test', 'chaotic'): 28
- ('test', 'regular'): 1
- ('val', 'chaotic'): 11

## Held-out systems with novelty (1.0 = typical distance between pretraining systems)

| system | split | class | D | chunk_lyap | ppp | k01 | novelty |
|---|---|---|---|---|---|---|---|
| GlukhovskyDolzhansky | test | chaotic | 3 | 3.00 | 40 | 0.95 | 0.49 |
| NewtonLiepnik | test | chaotic | 3 | 3.00 | 51 | 1.00 | 0.55 |
| HyperBao | test | chaotic | 4 | 3.00 | 19 | 0.92 | 0.69 |
| Qi | test | chaotic | 4 | 3.00 | 37 | 0.99 | 0.77 |
| Lorenz84 | test | chaotic | 3 | 3.47 | 100 | 1.00 | 0.78 |
| ACTAttractor | test | chaotic | 3 | 3.00 | 27 | 1.00 | 0.79 |
| YuWang | test | chaotic | 3 | 3.00 | 81 | 1.00 | 0.81 |
| Tigan | test | chaotic | 3 | 3.00 | 41 | 1.00 | 0.83 |
| HyperYan | test | chaotic | 4 | 3.00 | 49 | 0.99 | 0.85 |
| SprottE | test | chaotic | 3 | 3.00 | 25 | 1.00 | 0.85 |
| IntraguildPredation | test | chaotic | 3 | 3.00 | 30 | 0.98 | 0.88 |
| HindmarshRose | test | chaotic | 3 | 3.00 | 16 | 0.99 | 0.88 |
| NMRFeedbackBloch | test | chaotic | 3 | 3.00 | 15 | 0.99 | 0.90 |
| RosslerPrototype4 | test | chaotic | 3 | 3.00 | 25 | 0.54 | 1.01 |
| Hadley | test | chaotic | 3 | 3.00 | 13 | 1.00 | 1.01 |
| SprottTorus | test | chaotic | 3 | 3.00 | 31 | 0.99 | 1.02 |
| ItikBanksTumor | test | chaotic | 3 | 3.00 | 44 | 1.00 | 1.04 |
| ThreeWaveDecay | test | chaotic | 3 | 3.00 | 18 | 0.99 | 1.15 |
| SugamaHorton | test | chaotic | 3 | 3.00 | 15 | 0.98 | 1.19 |
| ArneodoVolterra | test | chaotic | 3 | 3.00 | 27 | 0.99 | 1.21 |
| BlasiusHuppertStone | test | chaotic | 3 | 3.00 | 17 | 0.68 | 1.22 |
| WindmiReduced | test | chaotic | 3 | 3.00 | 17 | 0.98 | 1.26 |
| SprottS | test | chaotic | 3 | 3.00 | 27 | 0.71 | 1.30 |
| Blasius | test | chaotic | 3 | 3.00 | 17 | 0.51 | 1.34 |
| BetaCellBurster | test | chaotic | 3 | 3.00 | 24 | 1.00 | 1.34 |
| YuWang2 | test | chaotic | 3 | 2.03 | 12 | 0.94 | 1.36 |
| ExcitableCell | test | chaotic | 3 | 3.00 | 21 | 1.00 | 1.37 |
| LorenzCoupled | test | chaotic | 6 | 3.00 | 73 | 1.00 | 1.46 |
| Torus | test | regular | 3 | 0.17 | 40 | -0.01 | 6.39 |
| LorenzStenflo | val | chaotic | 4 | 3.00 | 63 | 0.99 | 0.64 |
| HyperPang | val | chaotic | 4 | 3.00 | 51 | 0.90 | 0.74 |
| Lorenz96 | val | chaotic | 4 | 3.40 | 100 | 1.00 | 0.83 |
| PikovskyRabinovich | val | chaotic | 3 | 3.00 | 24 | 0.99 | 0.98 |
| WangChen | val | chaotic | 3 | 3.00 | 14 | 0.99 | 1.09 |
| KawczynskiStrizhak | val | chaotic | 3 | 3.00 | 36 | 0.96 | 1.13 |
| SprottMore | val | chaotic | 3 | 3.00 | 64 | 0.97 | 1.15 |
| AnishchenkoAstakhov | val | chaotic | 3 | 2.79 | 12 | 0.97 | 1.15 |
| Halvorsen | val | chaotic | 3 | 3.00 | 43 | 0.98 | 1.22 |
| SprottK | val | chaotic | 3 | 2.79 | 12 | 0.57 | 1.29 |
| SprottG | val | chaotic | 3 | 3.00 | 13 | 0.73 | 1.60 |

## Rejections

- ArecchiFeedbackLaser: reject:unbounded_or_collapsed
- ArnoldBeltramiChildress: reject:nonstationary
- ArnoldWeb: reject:nonstationary
- AtmosphericRegime: ambiguous
- BateHilker: ambiguous
- BeerRNN: ambiguous
- BickleyJet: reject:nonstationary
- BlinkingRotlet: reject:nonstationary
- BlinkingVortex: reject:nonstationary
- Bouali2: ambiguous
- CaTwoPlusQuasiperiodic: ambiguous
- CarrollRossler: ambiguous
- CellCycle: ambiguous
- Chua: ambiguous
- CoevolvingPredatorPrey: ambiguous
- ConsecutiveReactionCSTR: ambiguous
- Coullet: ambiguous
- DengLoladze: ambiguous
- DrivenPendulum: reject:nonstationary
- DynamicHallInstability: ambiguous
- DynasticCycle: ambiguous
- GenesioTesi: ambiguous
- GilpinSpiral: ambiguous
- GlycolyticOscillation: ambiguous
- GuckenheimerHolmes: ambiguous
- HastingsPowell: ambiguous
- HenonHeiles: ambiguous
- HyperCai: ambiguous
- HyperXu: ambiguous
- Hyperion: reject:nonstationary
- IkeuchiTomita: reject:nonstationary
- InertialFitzHughNagumo: ambiguous
- InteriorSquirmer: reject:nonstationary
- IsothermalChemical: ambiguous
- IteratedPrisonersDilemma: reject:unbounded_or_collapsed
- KlebanoffHastings: reject:screen
- Langford: ambiguous
- LarterBreakspear: ambiguous
- LinzSprott: ambiguous
- MacArthur: ambiguous
- Malasoma: reject:integration (_Timeout: )
- MarhlCalcium: ambiguous
- McCannYodzis: ambiguous
- MultiChua: ambiguous
- OneZonePulsator: reject:screen
- OscillatingFlow: reject:nonstationary
- ParametricPendulum: reject:nonstationary
- PehlivanWei: ambiguous
- PendularCavity: ambiguous
- RedQueen: reject:integration (_Timeout: )
- Sakarya: reject:integration (_Timeout: )
- SaturableAbsorberLaser: ambiguous
- SpinValveOscillator: reject:nonstationary
- SprottA: ambiguous
- SprottI: ambiguous
- SprottJerk: reject:integration (RuntimeError: integration status -1)
- SprottN: ambiguous
- SprottO: ambiguous
- SprottQ: reject:integration (RuntimeError: integration status -1)
- StickSlipOscillator: reject:integration (_Timeout: )
- SugunaSinha: ambiguous
- ThomasLabyrinth: reject:difficulty
- TimmermannJin: ambiguous
- TwoWaveParticle: reject:nonstationary
- UpadhyayRai: ambiguous
- Wei: ambiguous
- WillamowskiRossler: reject:screen