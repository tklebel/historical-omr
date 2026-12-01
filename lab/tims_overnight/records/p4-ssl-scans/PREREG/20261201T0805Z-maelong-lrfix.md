# PREREG p4 / E6 maelong — correction (written before any E6 compute)

PREREG/20261201T0800Z-maelong.md says "same lr 1.5e-4". E2's MAE (runs/mae_s0, scripts/musica_lane2.sh lane 0) actually ran with
--lr 1e-4 (1.5e-4 is only mae_cont.py's default). The intended and used value is E2's: --lr 1e-4, --workers 20, everything else as
written there. No other change. Nothing new seen since that prereg.
