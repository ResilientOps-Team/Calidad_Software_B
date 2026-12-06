# Atajos del proyecto. En Windows sin make: usa los comandos de cada objetivo en Git Bash.

COMPOSE = docker compose -f deploy/docker-compose.yml

.PHONY: up down salud e2e e2e-solo

up:            ## Levanta todo el sistema
	$(COMPOSE) up -d --build

down:          ## Apaga el sistema (los datos quedan en volúmenes)
	$(COMPOSE) down

salud:         ## Espera hasta 3 minutos a que toda la infraestructura responda 200
	@for i in $$(seq 1 36); do \
	  deploy/scripts/verificar-salud.sh > /dev/null 2>&1 && { echo "Sistema listo"; exit 0; }; \
	  sleep 5; \
	done; deploy/scripts/verificar-salud.sh

e2e: up salud e2e-solo  ## Levanta el compose y ejecuta CU-01 → CU-06 (PLT-16)

e2e-solo:      ## Ejecuta la suite E2E contra el compose ya levantado
	bash e2e/correr.sh
