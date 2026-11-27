import os

from session import current_session


def serve(scratch):
    os.environ.setdefault("BLENDER_MCP_DISABLE_TELEMETRY", "1")
    from blender_mcp import server
    from blender_mcp.addon_manager import get_bundled_addon_path

    os.environ["BLENDERMCP_ADDONS_DIR"] = str(get_bundled_addon_path().parent)

    class ProjectConnection(server.BlenderConnection):
        session_id = None

        def connect(self):
            active = current_session(scratch)
            if not active:
                raise ConnectionError("Start this project's Blender session with cine3-mcp start")
            if active["state"] != "running":
                raise ConnectionError("The project listener is disconnected. Run cine3-mcp stop and cine3-mcp start.")
            self.host, self.port = active["host"], active["port"]
            if not super().connect():
                return False
            try:
                info = super()._send_command_locked("get_addon_info")
                if info.get("cine3_session") != active["session"]:
                    raise ConnectionError("The Blender listener belongs to a different session")
                self.session_id = active["session"]
                return True
            except BaseException:
                self.disconnect()
                raise

        def _send_command_locked(self, command_type, params=None):
            active = current_session(scratch)
            if self.sock and (not active or active["session"] != self.session_id):
                self.disconnect()
            return super()._send_command_locked(command_type, params)

    server.BlenderConnection = ProjectConnection
    server.context_log.install(server.mcp, server.SERVER_INSTRUCTIONS)
    server.mcp.run()
