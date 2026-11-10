cd /data/nfs/ruggsea/historical-omr
# nested build, journal seeded from rendered-32k-lmx (read only; no-op when already seeded); CAP from env (default 34); exit code logged
export BUILD_ARGS="--cap ${CAP:-34} --nested --reuse-from data/datasets/rendered-32k-lmx"
bash ops/chain_render_lines.sh rendered-128k-lmx 0
echo "EXIT $? $(date -u +%T)"
