<p align="center">
  <img src="docs/assets/cine3.svg" alt="Cine3" width="260">
</p>

![Raw and graded frames of a waterfront shot with a ColorChecker in the foreground](docs/assets/waterfront-grade.png)

Cine3 gives agents an editable cinema post-production workspace from rushes to archive. Cut picture and sound in Blender’s Video Sequencer, build VFX and grades in its compositor, exchange timelines with OpenTimelineIO, process audio with SoundFile and SciPy, and verify archive copies with BagIt. Agents can use the full native APIs or write their own project tools.

## Start a project

Cine3 runs on Apple silicon Macs. Download and unpack the repository ZIP from GitHub. In Terminal, switch to a fresh media project directory and run the setup script from the unpacked copy. Homebrew’s installer may prompt for administrator access or Apple’s Command Line Tools on first use.

```sh
/bin/sh "/path/to/cine3/bin/setup.sh"
```

Setup installs Homebrew when needed, then installs or updates Blender LTS, GIMP, Kdenlive, Node.js, Git and the rest of the post-production toolchain. Rerun it from the media project to refresh the tools. If Node.js and Git are already available, the npm entry point runs the same setup.

```sh
npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
```

Put your footage in `raws/`, open the project directory in Codex, Claude Code or another harness, and describe the cut, mix or finish you want. The finished render goes in `output/` and the editable project stays in `cinescratch/progress/`. [Project guide](docs/project-guide.md)

Agents can start, inspect and stop the project’s Blender session with `cine3-mcp start`, `cine3-mcp status` and `cine3-mcp stop` from the activated project shell. [Connect to Blender and grade a shot](docs/project-guide.md#work-in-blender)

For delivery to phones, TVs and streaming platforms, Cine3 provides MediaInfo, ArgyllCMS display tools and a colour inspector that compares the container tags with the encoded video. [Video delivery handbook](.agents/skills/video-delivery/SKILL.md)

For music, agents can search YouTube, extract audio, measure beats and audition cues against dialogue. The macOS installer includes ossia score for editing cues, crossfades and automation against a reference movie. [Music supervision](.agents/skills/music-supervision/SKILL.md)

## License

Cine3 is licensed under the [MIT License](LICENSE).

Third-party workstation tools and their maintainers are credited in [Acknowledgments](ACKNOWLEDGMENTS.md). Each initialized workspace includes a copy in `cinescratch/.cine3/`.
