import random


def handle_request(env, request_id, server, avg_service_time, metrics, verbose=True):
    arrival_time = env.now

    req = server.request()

    queue_on_arrival = len(server.queue)
    metrics.record_arrival(arrival_time, queue_on_arrival)

    if verbose:
        print(f"[{env.now:8.2f}s] Request {request_id:>4} arrived   (queue: {queue_on_arrival})")

    yield req

    service_start_time = env.now
    wait_time = service_start_time - arrival_time

    queue_after_start = len(server.queue)
    metrics.record_service_start(service_start_time, queue_after_start)

    if verbose:
        print(f"[{env.now:8.2f}s] Request {request_id:>4} started   (waited {wait_time:.2f}s, queue: {queue_after_start})")

    service_time = random.expovariate(1.0 / avg_service_time)
    yield env.timeout(service_time)

    metrics.record_completion(env.now)

    metrics.record_request_detail(
        request_id         = request_id,
        arrival_time       = arrival_time,
        service_start_time = service_start_time,
        completion_time    = env.now,
    )

    if verbose:
        print(f"[{env.now:8.2f}s] Request {request_id:>4} finished  (service: {service_time:.2f}s)")

    server.release(req)
