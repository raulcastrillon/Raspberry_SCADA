import asyncio
import sys
import main

try:
    # Inicia el bucle principal
    asyncio.run(main.main())
except Exception as e:
    print("An error occurred during boot:")
    sys.print_exception(e)
