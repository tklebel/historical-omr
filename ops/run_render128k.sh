cd /data/nfs/ruggsea/historical-omr
# cap 22 nested, journal seeded from rendered-32k-lmx (read only); exit code logged
export BUILD_ARGS="--cap 22 --nested --reuse-from data/datasets/rendered-32k-lmx"
bash ops/chain_render_lines.sh rendered-128k-lmx 0
echo "EXIT $? $(date -u +%T)"
