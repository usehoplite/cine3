<p align="center">
  <img src="docs/assets/cine3.svg" alt="Cine3" width="260">
</p>

![Raw and graded frames of a waterfront shot with a ColorChecker in the foreground](docs/assets/waterfront-grade.png)

Cine3 gives agents a live Blender MCP session and Blender’s Python API to build editable, node-based colour grades.

## Start a project

Run this in a fresh project directory with Node.js 22 or later and Git access to this repository.

```sh
npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
```

Put your footage in `raws/`, open the project directory in Codex, Claude Code or another harness, and describe the look you want. The finished render goes in `output/` and the editable Blender scene stays in `cinescratch/progress/`. [Project guide](docs/project-guide.md)

Agents can start, inspect and stop the project’s Blender session with `cine3-mcp start`, `cine3-mcp status` and `cine3-mcp stop` from the activated project shell. [Connect to Blender and grade a shot](docs/project-guide.md#work-in-blender)

For delivery to phones, TVs and streaming platforms, Cine3 provides MediaInfo, ArgyllCMS display tools and a colour inspector that compares the container tags with the encoded video. [Video delivery handbook](.agents/skills/video-delivery/SKILL.md)
