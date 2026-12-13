import random
from simulation.server import handle_request


def generate_requests(env, server, avg_arrival_interval, avg_service_time, metrics, verbose=True):
    request_id = 1

    while True:
        inter_arrival_time = random.expovariate(1.0 / avg_arrival_interval)
        yield env.timeout(inter_arrival_time)

        env.process(
            handle_request(env, request_id, server, avg_service_time, metrics, verbose)
        )
        request_id += 1
