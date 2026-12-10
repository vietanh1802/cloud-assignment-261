"""Export the three illustrative metric charts as separate, clean PNGs."""
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
BLUE, ORANGE, PALE = '#1e4e79', '#d9660d', '#9bb8d0'

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 14,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.labelcolor': BLUE,
    'xtick.color': BLUE,
    'ytick.color': BLUE,
})

CHARTS = [
    ('counter', 'Counter', 'Cumulative; increases or resets.'),
    ('gauge', 'Gauge', 'Current value; rises or falls.'),
    ('histogram', 'Histogram', 'Counts observations in ranges.'),
]

for name, title, description in CHARTS:
    fig = plt.figure(figsize=(6, 5), facecolor='white')
    fig.text(.5, .93, title, ha='center', va='top', fontsize=23, weight='bold')
    fig.text(.5, .82, description, ha='center', va='top', fontsize=14)
    ax = fig.add_axes([.18, .17, .77, .51])
    ax.grid(axis='y', color='#e1e6eb', linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines['left'].set_color('#a7b8c7')
    ax.spines['bottom'].set_color('#a7b8c7')

    if name == 'counter':
        ax.step(range(6), [0, 2, 3, 7, 7, 9], where='post', color=BLUE, linewidth=2.6)
        ax.set(xlabel='Time', ylabel='Total requests', xticks=[0, 5],
               yticks=[0, 5, 10], ylim=(0, 10))
    elif name == 'gauge':
        ax.plot(range(6), [3, 8, 6, 10, 5, 7], 'o-', color=ORANGE,
                linewidth=2.6, markersize=6)
        ax.set(xlabel='Time', ylabel='Active workers', xticks=[0, 5],
               yticks=[0, 5, 10], ylim=(0, 11))
    else:
        ax.bar([0, 1, 2], [7, 2, 1], color=[BLUE, PALE, ORANGE], width=.75)
        ax.set(xlabel='Duration (ms)', ylabel='Request count', xticks=[0, 1, 2],
               xticklabels=['0-100', '100-500', '>500'], yticks=[0, 4, 8], ylim=(0, 8))

    ax.xaxis.labelpad = 10
    ax.yaxis.labelpad = 8
    output = ROOT / f'metric-{name}.png'
    fig.savefig(output, dpi=300, facecolor='white')
    plt.close(fig)
    print(output)
