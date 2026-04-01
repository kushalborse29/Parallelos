from flask import Flask, render_template, request, jsonify

app = Flask(__name__)


def static_partitioning(processes, num_cores):
    """
    Static Partitioning: assign processes to cores round-robin by arrival order,
    then run FCFS independently on each core.
    """
    if not processes:
        return [], [], 0, 0

    # Sort by arrival time
    sorted_procs = sorted(enumerate(processes), key=lambda x: (x[1]['arrival'], x[0]))

    # Assign to cores round-robin
    core_queues = [[] for _ in range(num_cores)]
    for i, (orig_idx, p) in enumerate(sorted_procs):
        core_queues[i % num_cores].append((orig_idx, p))

    gantt_per_core = [[] for _ in range(num_cores)]
    results = {}

    for core_id, queue in enumerate(core_queues):
        time = 0
        for orig_idx, p in queue:
            start = max(time, p['arrival'])
            end = start + p['burst']
            gantt_per_core[core_id].append({
                'pid': p['pid'],
                'start': start,
                'end': end,
                'core': core_id
            })
            turnaround = end - p['arrival']
            waiting = turnaround - p['burst']
            results[orig_idx] = {
                **p,
                'core': core_id,
                'finish': end,
                'turnaround': turnaround,
                'waiting': waiting
            }
            time = end

    result_list = [results[i] for i in range(len(processes))]

    total_burst = sum(p['burst'] for p in processes)
    max_finish = max((r['finish'] for r in result_list), default=0)
    cpu_util = (total_burst / (num_cores * max_finish) * 100) if max_finish > 0 else 0
    avg_tat = sum(r['turnaround'] for r in result_list) / len(result_list) if result_list else 0

    return gantt_per_core, result_list, round(cpu_util, 1), round(avg_tat, 1)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/simulate', methods=['POST'])
def simulate():
    data = request.json
    processes = data.get('processes', [])
    num_cores = int(data.get('num_cores', 2))

    if not processes:
        return jsonify({'error': 'No processes provided'}), 400

    try:
        gantt_per_core, result_list, cpu_util, avg_tat = static_partitioning(processes, num_cores)
        return jsonify({
            'gantt_per_core': gantt_per_core,
            'result': result_list,
            'cpu_utilization': cpu_util,
            'avg_turnaround': avg_tat,
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)