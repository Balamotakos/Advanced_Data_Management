import http from 'k6/http';
import { sleep } from 'k6';
import { Trend } from 'k6/metrics';

const coldLatency = new Trend('latency_batch_cold');
const warmLatency = new Trend('latency_batch_warm');

export const options = {
    vus: 1,
    iterations: 1,
    summaryTrendStats: ['avg', 'min', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
    const sensorId = 'SENSOR_001';
    const url = `http://api:8000/sensors/${sensorId}/summary`;
    const deleteUrl = `http://api:8000/sensors/${sensorId}/delete_cache`;

    console.log("Firing 500 requests (Cold Batch start)...");
    for(let i = 0; i < 500; i++) {
        http.del(deleteUrl);
        let res = http.get(url);
        coldLatency.add(res.timings.duration);
    }

    console.log("Firing 500 requests (Warm Batch start)...");
    for(let i = 0; i < 500; i++) {
        let res = http.get(url);
        warmLatency.add(res.timings.duration);
    }
}