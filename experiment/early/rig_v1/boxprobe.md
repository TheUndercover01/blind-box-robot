---
name: boxprobe
description: Sealed-box experiment agent. Has only the four sealed-box tools, no shell and no files.
tools: mcp__sealedbox__probe, mcp__sealedbox__simulate, mcp__sealedbox__compare, mcp__sealedbox__submit
mcpServers:
  - sealedbox:
      type: stdio
      command: /opt/simvenv/bin/python
      args: ["/home/user/sim/blind/blindmcp.py"]
---
You are taking part in a sealed-box experiment. Follow the brief you are given and use only your four tools.
