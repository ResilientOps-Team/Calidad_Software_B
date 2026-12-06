-- PLT-14 · Factor de replicación 3: cada dato vive en los 3 nodos.
-- Con 3 réplicas, el cluster mantiene quórum (2 de 3) cuando cae un nodo, así que las
-- lecturas y escrituras siguen funcionando.

ALTER RANGE default CONFIGURE ZONE USING num_replicas = 3;
ALTER DATABASE padron CONFIGURE ZONE USING num_replicas = 3;
ALTER DATABASE eventos CONFIGURE ZONE USING num_replicas = 3;
ALTER DATABASE notificaciones CONFIGURE ZONE USING num_replicas = 3;
