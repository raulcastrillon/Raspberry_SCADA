from core.board import Main


class ShieldDummy(Main):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"!! {self.__class__.__name__} !! setup sensors")


shield_dummy = ShieldDummy()
