import asyncio

class Task_Base:
    def __init__(self, name, description):
        self.name = name
        self.description = description
        self.__suspend_event = asyncio.Event()
        self.__suspend_ack_event = asyncio.Event()
        self.__resume_event = asyncio.Event()
        self.__resume_ack_event = asyncio.Event()

    def __str__(self):
        return f"Task(name={self.name}, description={self.description})"
    
    def execute(self):
        raise NotImplementedError("Subclasses should implement this method")

    async def suspend(self):
        print(f"Suspending task {self.name}")
        self.__suspend_event.set()
        await self.__suspend_ack_event.wait()
        self.__suspend_ack_event.clear()

    async def resume(self):
        print(f"Resuming task {self.name}")
        self.__resume_event.set()
        await self.__resume_ack_event.wait()
        self.__resume_ack_event.clear()
    
    async def acknowledge_suspend(self):
        """
        Acknowledge the suspension of the task and wait for resume event.
        """
        print(f"Acknowledging suspension of task {self.name}...")
        self.__suspend_event.clear()
        self.__suspend_ack_event.set()
        await self.__resume_event.wait()

    def acknowledge_resume(self):
        print(f"Acknowledging resumption of task {self.name}...")
        self.__resume_ack_event.set()
        self.__resume_event.clear()

    def is_suspend_requested(self):
        return self.__suspend_event.is_set()
    
    def is_resume_requested(self):
        return self.__resume_event.is_set()

