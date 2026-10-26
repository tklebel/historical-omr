"""list_fetch with the stricter trip rule asked for 10-31 clearing: 2 consecutive 429/403/503 answers trip the host (polite default 5)."""
import runpy, sys
import ingest.polite as polite
polite.TRIP_AFTER = 2
sys.argv = ["ingest.list_fetch"] + sys.argv[1:]
runpy.run_module("ingest.list_fetch", run_name="__main__")
