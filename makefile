# Variables
PYTHON=python3
VENV=.venv
ACTIVATE=. $(VENV)/bin/activate

# ========================
# Comandos principales
# ========================

# Crear entorno virtual
venv:
	$(PYTHON) -m venv $(VENV)

# Instalar dependencias
install: venv
	$(ACTIVATE) && pip install --upgrade pip
	$(ACTIVATE) && pip install -r requirements.txt

# Ejecutar la aplicación
run:
	$(ACTIVATE) && $(PYTHON) main.py

# Ejecutar pruebas unitarias
test:
	$(ACTIVATE) && pytest tests/

# Analizar estilo de código con flake8
lint:
	$(ACTIVATE) && flake8 threads/ main.py

# Limpiar archivos temporales
clean:
	rm -rf __pycache__ .pytest_cache *.pyc *.pyo logs/*.log

# Empaquetar el proyecto
build:
	$(ACTIVATE) && python setup.py sdist bdist_wheel

# ========================
# Atajos útiles
# ========================

# Instalar y correr en un solo paso
all: install run
