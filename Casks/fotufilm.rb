cask "fotufilm" do
  version "1.18"
  sha256 "c53e2da29824fad682836ad4ec03f18fc6f9aca4098c8f3ae33e9e7b2c9da29e"

  url "https://github.com/DhaliwalX/fotufilm-engine/releases/download/v#{version}/Fotufilm-macOS.zip"
  name "Fotufilm"
  desc "Film stock simulation for photographs and video"
  homepage "https://github.com/DhaliwalX/fotufilm-engine"

  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "Fotufilm.app"
end
