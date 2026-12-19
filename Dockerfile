# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
# Runs the proved Linux program on any computer with Docker, including Macs and Windows PCs.
# Put the verified build at ./markdown (from the GitHub release, or out/markdown from scripts/prove-program.sh):
#   docker build --platform linux/amd64 -t rattle-markdown .
#   docker run --rm -i --platform linux/amd64 rattle-markdown < post.md > post.html
# The program is statically linked, so the image holds nothing else.
FROM scratch
COPY markdown /markdown
ENTRYPOINT ["/markdown"]
