def spawn(cls, loc, rot):
    tr = u.Transform(location=u.Vector(*loc), rotation=u.Rotator(**rot))
    obj = u.get_default_object(g).call_method(
        "BeginDeferredActorSpawnFromClass",
        (
            world,
            cls.static_class(),
            tr,
            u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,
            None,
        ),
    )
    return u.get_default_object(g).call_method("FinishSpawningActor", (obj, tr))
