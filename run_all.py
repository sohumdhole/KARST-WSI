"""Run the full KARST-WSI pipeline in order (Steps 1-9)."""
import subprocess, sys, time
STEPS = ["s01a_delineate", "s01b_forcing", "s01c_attributes", "s01d_figures", "s04_calibrate", "s04b_figures",
         "s05_uncertainty", "s06_regionalise", "s07_nitrate", "s07b_figures", "s08_decision", "s08b_figures",
         "s08c_explorer", "s09a_overview", "s09b_powerbi_data", "s09c_powerbi_project"]
for s in STEPS:
    t = time.time()
    print(f"==> {s}", flush=True)
    subprocess.run([sys.executable, f"scripts/{s}.py"], check=True)
    print(f"    done in {time.time() - t:.0f} s", flush=True)
