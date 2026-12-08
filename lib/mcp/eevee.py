import bpy


def select_eevee(scene):
    engines = ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT")
    if scene.render.engine in engines:
        return
    for engine in engines:
        try:
            scene.render.engine = engine
            return
        except TypeError:
            continue
    raise RuntimeError("The selected Blender installation does not provide EEVEE")


if __name__ == "__main__":
    select_eevee(bpy.context.scene)
