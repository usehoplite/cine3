cask "video-wave" do
  version "1.1.5"
  sha256 "58d2a15cca84982179c0e676a841340d9b0320a232b8febc49a50cc5107f4a69"

  url "https://download.video-wave.app/mac/Wave-#{version}-arm64.dmg"
  name "Wave"
  desc "Motion editor with an MCP server for video editing"
  homepage "https://video-wave.app/"

  depends_on arch: :arm64
  depends_on macos: ">= :ventura"

  app "Wave.app", target: "Video Wave.app"
end
