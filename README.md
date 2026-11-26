<p align="center">
  <img src="docs/assets/cine3.svg" alt="Cine3" width="260">
</p>

![Raw and graded frames of a waterfront shot with a ColorChecker in the foreground](docs/assets/waterfront-grade.png)

Cine3 lets you grade footage in Blender with Codex. In this waterfront shot, the water shifts from grey to blue and the skin tones warm up.

## Start a project

Run this in a fresh project directory with Node.js 22 or later and Git access to this repository.

```sh
npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
```

Put your footage in `raws/`, open the project directory in Codex, and describe the look you want. The finished render goes in `output/` and the editable Blender scene stays in `cinescratch/progress/`. [Project guide](docs/project-guide.md)
