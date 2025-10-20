from colorama import Fore, Style, init
import asyncio
import main_raspberry  # importa el módulo

init(autoreset=True)
print(Fore.GREEN + "[OK] Into BOOT")

# Inicia el bucle principal
if __name__ == "__main__":
    asyncio.run(main_raspberry.main())
