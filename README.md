<p align="center">
  <img src="docs/assets/cine3.svg" alt="Cine3" width="260">
</p>

![Raw and graded frames of a waterfront shot with a ColorChecker in the foreground](docs/assets/waterfront-grade.png)

Cine3 gives agents an editable cinema post-production workspace from rushes to archive. Cut dialogue, animate titles and reframe social versions in Wave. Build 3D shots, tracked composites and grades in Blender, exchange timelines with OpenTimelineIO, process audio with SoundFile and SciPy, and verify archive copies with BagIt. Agents can use the full native APIs or write their own project tools.

## Start a project

On an Apple silicon Mac with Node.js 22 or later, npm and Git available, open Terminal in a fresh media project directory and run

```sh
npx --yes --allow-git=root "git+https://github.com/usehoplite/cine3.git#main"
```

or give your agent this prompt

```text
Set up Cine3 in a fresh project folder using the install instructions at
https://github.com/usehoplite/cine3#start-a-project. Once setup succeeds,
tell me the full path to the raws/ folder where I can put my footage and audio for editing.
```

This command installs Homebrew if needed, installs or updates the post-production tools, and initializes the current directory. Homebrew may prompt for administrator access or Apple’s Command Line Tools. Rerun the same command from the project directory to refresh it.

Put your footage in `raws/`, open the project directory in Codex, Claude Code or another harness, and describe the cut, mix or finish you want. The finished render goes in `output/` and the editable project stays in `cinescratch/progress/`. [Project guide](docs/project-guide.md)

Agents can start, inspect and stop the project’s Blender session with `cine3-mcp start`, `cine3-mcp status` and `cine3-mcp stop` from the activated project shell. [Connect to Blender and grade a shot](docs/project-guide.md#work-in-blender)

For delivery to phones, TVs and streaming platforms, Cine3 provides MediaInfo, ArgyllCMS display tools and a colour inspector that compares the container tags with the encoded video. [Video delivery handbook](.agents/skills/video-delivery/SKILL.md)

Cine3 installs Fotufilm for film-stock simulation and registers the Fontpool MCP server in Codex and Claude Code for choosing and downloading typefaces for on-screen text.

For music, agents can search YouTube, extract audio, measure beats and audition cues against dialogue. The macOS installer includes ossia score for editing cues, crossfades and automation against a reference movie. [Music supervision](.agents/skills/music-supervision/SKILL.md)

## Kinema review

Teams that review cuts in Kinema can let agents publish renders and answer review notes from the project. Set `CINE3_KINEMA=1` and `KINEMA_SERVER` to your Kinema server URL when you run the setup command. Cine3 then registers the `kinema` MCP server in Codex and Claude Code and installs the [Kinema skill](.agents/skills/kinema/SKILL.md).

```sh
CINE3_KINEMA=1 KINEMA_SERVER=https://kinema.example.com npx --yes --allow-git=root "git+https://github.com/usehoplite/cine3.git#main"
```

Codex and Claude Code send `KINEMA_API_KEY` from their environment. Claude Code also uses a key stored with `kinema login --key` for that server, and prefers it when both are set. Cine3 never writes the key into the project. Rerun setup without `CINE3_KINEMA` to remove the server and skill.

## License

Cine3 is licensed under the [MIT License](LICENSE).

Third-party workstation tools and their maintainers are credited in [Acknowledgments](ACKNOWLEDGMENTS.md). Each initialized workspace includes a copy in `cinescratch/.cine3/`.
