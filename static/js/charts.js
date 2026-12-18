let knowledgeChart = null, trendChart = null;

function renderKnowledgeChart(distribution) {
    const ctx = document.getElementById('knowledgeChart');
    if (!ctx) return;
    if (knowledgeChart) knowledgeChart.destroy();
    const colors = ['#4F46E5','#7C3AED','#EC4899','#F59E0B','#10B981','#3B82F6','#EF4444','#8B5CF6','#06B6D4','#84CC16'];
    knowledgeChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: distribution.map(d => d.tag),
            datasets: [{
                label: 'Error Count', data: distribution.map(d => d.count),
                backgroundColor: distribution.map((_,i) => colors[i%colors.length]+'CC'),
                borderRadius: 8, borderSkipped: false,
            }]
        },
        options: {
            responsive: true, indexAxis: 'y',
            plugins: { legend: { display: false } },
            scales: { x: { beginAtZero: true, ticks: { stepSize: 1 } } }
        }
    });
}

function renderTrendChart(trend) {
    const ctx = document.getElementById('trendChart');
    if (!ctx) return;
    if (trendChart) trendChart.destroy();
    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: trend.map(t => t.date.slice(5)),
            datasets: [{
                label: 'Accuracy %', data: trend.map(t => t.rate),
                borderColor: '#4F46E5', backgroundColor: 'rgba(79,70,229,0.08)',
                fill: true, tension: 0.4, pointRadius: 3,
                pointBackgroundColor: '#4F46E5', pointBorderColor: '#fff', pointBorderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false }, tooltip: { callbacks: { label: ctx => ctx.raw !== null ? `Accuracy: ${ctx.raw}%` : 'No data' } } },
            scales: { y: { min: 0, max: 100, ticks: { callback: v => v+'%' } } }
        }
    });
}
