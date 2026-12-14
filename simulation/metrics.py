class Metrics:

    def __init__(self, sim_duration, num_servers=1):
        self.sim_duration = sim_duration
        self.num_servers  = num_servers
        self.arrival_times    = []
        self.service_start    = []
        self.completion_times = []
        self._queue_history   = []
        self.request_records  = []

    def record_arrival(self, now, queue_length):
        self.arrival_times.append(now)
        self._queue_history.append((now, queue_length))

    def record_service_start(self, now, queue_length):
        self.service_start.append(now)
        self._queue_history.append((now, queue_length))

    def record_completion(self, now):
        self.completion_times.append(now)

    def record_request_detail(self, request_id, arrival_time,
                              service_start_time, completion_time):
        waiting_time  = service_start_time - arrival_time
        service_time  = completion_time    - service_start_time
        response_time = completion_time    - arrival_time
        self.request_records.append({
            "request_id":           request_id,
            "arrival_time":         round(arrival_time,         4),
            "service_start_time":   round(service_start_time,   4),
            "completion_time":      round(completion_time,      4),
            "waiting_time":         round(waiting_time,         4),
            "service_time":         round(service_time,         4),
            "response_time":        round(response_time,        4),
        })

    def _avg_waiting_time(self):
        if self.request_records:
            return sum(r["waiting_time"] for r in self.request_records) / len(self.request_records)
        n = len(self.service_start)
        if n == 0:
            return 0.0
        total_wait = sum(
            self.service_start[i] - self.arrival_times[i]
            for i in range(n)
        )
        return total_wait / n

    def _avg_response_time(self):
        if self.request_records:
            return sum(r["response_time"] for r in self.request_records) / len(self.request_records)
        n = len(self.completion_times)
        if n == 0:
            return 0.0
        total_response = sum(
            self.completion_times[i] - self.arrival_times[i]
            for i in range(n)
        )
        return total_response / n

    def _throughput(self):
        completed = len(self.completion_times)
        duration_minutes = self.sim_duration / 60.0
        return completed / duration_minutes

    def _server_utilization(self):
        if self.request_records:
            total_busy = sum(r["service_time"] for r in self.request_records)
        else:
            n = len(self.completion_times)
            if n == 0:
                return 0.0
            total_busy = sum(
                self.completion_times[i] - self.service_start[i]
                for i in range(n)
            )
        total_capacity = self.sim_duration * self.num_servers
        return (total_busy / total_capacity) * 100.0

    def _avg_queue_length(self):
        if not self._queue_history:
            return 0.0

        history = sorted(self._queue_history, key=lambda x: x[0])

        weighted_sum = 0.0
        for i in range(len(history)):
            q_length = history[i][1]
            t_start  = history[i][0]
            t_end = history[i + 1][0] if i + 1 < len(history) else self.sim_duration
            duration = t_end - t_start
            weighted_sum += q_length * duration

        return weighted_sum / self.sim_duration

    def get_results(self):
        arrived    = len(self.arrival_times)
        completed  = len(self.completion_times)
        unfinished = arrived - completed

        return {
            "avg_waiting_time":    self._avg_waiting_time(),
            "avg_response_time":   self._avg_response_time(),
            "throughput":          self._throughput(),
            "server_utilization":  self._server_utilization(),
            "avg_queue_length":    self._avg_queue_length(),
            "arrived":             arrived,
            "completed":           completed,
            "unfinished":          unfinished,
        }

    def report(self):
        r = self.get_results()

        print("=" * 60)
        print("  PERFORMANCE METRICS")
        print("=" * 60)
        print(f"  Requests arrived          : {r['arrived']}")
        print(f"  Requests completed        : {r['completed']}")
        print(f"  Requests still in system  : {r['unfinished']}")
        print("-" * 60)
        print(f"  Avg Waiting Time          : {r['avg_waiting_time']:.2f} s")
        print(f"  Avg Response Time         : {r['avg_response_time']:.2f} s")
        print(f"  Throughput                : {r['throughput']:.2f} requests/min")
        print(f"  Server Utilization        : {r['server_utilization']:.2f} %")
        print(f"  Avg Queue Length          : {r['avg_queue_length']:.4f} requests")
        print("=" * 60)
