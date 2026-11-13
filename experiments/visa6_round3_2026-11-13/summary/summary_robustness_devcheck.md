Strength of the fixed test perturbations (fsad/perturb.py) on normal development images (10 per category, never references or calibration), measured at the 448 px model input (grey levels). Descriptive only: the severities were fixed before this check and are not changed.

Mean over categories:

              psnr_db   ssim
perturbation
blur           29.794  0.770
brightness     18.665  0.914
jpeg           42.536  0.976
noise          34.872  0.870
rotate         19.895  0.515

SSIM per category:

perturbation   blur  brightness   jpeg  noise  rotate
category
candle        0.901       0.926  0.974  0.836   0.719
capsules      0.669       0.902  0.973  0.896   0.290
cashew        0.471       0.896  0.988  0.949   0.220
chewinggum    0.767       0.910  0.984  0.894   0.402
fryum         0.872       0.918  0.970  0.814   0.594
pipe_fryum    0.938       0.934  0.969  0.833   0.863

Geometric perturbation, anomalous test masks that leave the view (mask geometry only):

  category perturbation  anomalous_with_mask  mask_leaves_view
    candle       rotate                  100                 0
  capsules       rotate                  100                 0
    cashew       rotate                  100                 0
chewinggum       rotate                  100                 0
     fryum       rotate                  100                 0
pipe_fryum       rotate                  100                 0
