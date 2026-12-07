-- PLT-28 · Apagado ordenado de un nodo (`docker stop nodo-centro`) sin errores para los servicios.
--
-- Sin esto, el nodo deja de aceptar conexiones nuevas en cuanto empieza a apagarse, pero HAProxy
-- tarda hasta 6 s (3 chequeos fallidos cada 2 s) en dejar de enviarle tráfico. En la simulación
-- de PLT-28 eso dio respuestas 500 ("server is not accepting clients, try another node").
--
-- initial_wait: el nodo responde "no listo" en /health?ready=1 pero sigue aceptando conexiones
--   durante 8 s, más que los 6 s que tarda HAProxy en sacarlo.
-- connections.timeout: espera hasta 15 s a que los clientes cierren sus conexiones antes de
--   cortarlas; los pools con pre-ping las reemplazan por conexiones a otro nodo.
-- Todo cabe en el `stop_grace_period: 60s` de los nodos en docker-compose.yml.

SET CLUSTER SETTING server.shutdown.initial_wait = '8s';
SET CLUSTER SETTING server.shutdown.connections.timeout = '15s';
