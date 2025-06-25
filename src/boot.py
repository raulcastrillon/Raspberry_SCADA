import asyncio
import sys
import time
import main
import machine

try:
    # Inicia el bucle principal
    asyncio.run(main.main())
except Exception as e:
    print("An error occurred during boot:")
    sys.print_exception(e)
    time.sleep(2)
    machine.reset()
