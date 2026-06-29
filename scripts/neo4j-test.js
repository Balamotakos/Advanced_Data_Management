import http from 'k6/http';
import { sleep, check } from 'k6';
import { Trend } from 'k6/metrics';

// Create custom trends to track latency for each depth separately
const latencies = {
    1: new Trend('latency_depth_1'),
    2: new Trend('latency_depth_2'),
    3: new Trend('latency_depth_3'),
    4: new Trend('latency_depth_4'),
    5: new Trend('latency_depth_5'),
    6: new Trend('latency_depth_6'),
    7: new Trend('latency_depth_7'),
    8: new Trend('latency_depth_8'),
};

export const options = {
    vus: 1, // Single user to measure pure database/API latency without concurrency queuing
    iterations: 1,
};

export default function () {
    // We use the top-level Grid Supply Point since it has the deepest downstream tree
    const nodeId = 'NODE_000001'; // GSP_NORTH

    console.log("Starting Neo4j Depth Test...");

    for (let depth = 1; depth <= 8; depth++) {
        console.log(`Testing depth ${depth}...`);
        for (let iter = 0; iter < 30; iter++) {
            const res = http.get(`http://localhost:8000/grid/fault-impact/${nodeId}?max_depth=${depth}`);
            
            check(res, { 'status was 200': (r) => r.status === 200 });
            latencies[depth].add(res.timings.duration); // Log duration for this specific depth
            
            sleep(0.05); // Tiny pause to avoid flooding the TCP stack
        }
    }
}