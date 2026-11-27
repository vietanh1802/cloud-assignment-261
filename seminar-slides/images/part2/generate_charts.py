"""Illustrative teaching charts, with synthetic inputs; no demo measurements."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
BLUE, ORANGE, PALE = '#1e4e79', '#d9660d', '#9bb8d0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'axes.labelcolor': BLUE,
                     'xtick.color': BLUE, 'ytick.color': BLUE})

def clean(ax):
    ax.grid(axis='y', color='#e1e6eb', linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines['left'].set_color('#a7b8c7')
    ax.spines['bottom'].set_color('#a7b8c7')

fig, axes = plt.subplots(1, 3, figsize=(8.3, 1.95), layout='constrained')
t = np.arange(6)
axes[0].step(t, [0, 2, 3, 7, 7, 9], where='post', color=BLUE, linewidth=2.6)
axes[0].set(xlabel='Time', ylabel='Total requests', xticks=[0, 5], yticks=[0, 5, 10], ylim=(0, 10))
axes[1].plot(t, [3, 8, 6, 10, 5, 7], 'o-', color=ORANGE, linewidth=2.6, markersize=4)
axes[1].set(xlabel='Time', ylabel='Active workers', xticks=[0, 5], yticks=[0, 5, 10], ylim=(0, 11))
axes[2].bar([0, 1, 2], [7, 2, 1], color=[BLUE, PALE, ORANGE], width=.75)
axes[2].set(xlabel='Duration (ms)', ylabel='Request count', xticks=[0, 1, 2],
            xticklabels=['0-100', '100-500', '>500'], yticks=[0, 4, 8], ylim=(0, 8))
axes[2].tick_params(axis='x', labelsize=10)
for ax in axes:
    clean(ax)
fig.savefig(ROOT / 'metric-types.pdf', transparent=True)
plt.close(fig)

fig, ax = plt.subplots(figsize=(4.2, 3.0), layout='constrained')
durations = [100] * 9 + [1600]
ax.bar(range(1, 11), durations, color=[BLUE] * 9 + [ORANGE], width=.7)
ax.axhline(np.mean(durations), color=ORANGE, linestyle='--', linewidth=1.8, label='Mean: 250 ms')
ax.set(xlabel='Request', ylabel='Duration (ms)', xticks=[1, 5, 10], yticks=[0, 800, 1600], ylim=(0, 1780))
ax.legend(loc='upper left', frameon=False, fontsize=12)
ax.tick_params(labelsize=17)
ax.xaxis.label.set_size(18)
ax.yaxis.label.set_size(18)
ax.legend(loc='upper left', frameon=False, fontsize=15)
clean(ax)
fig.savefig(ROOT / 'latency-distribution.pdf', transparent=True)
plt.close(fig)

fig, ax = plt.subplots(figsize=(10.0, 2.2), layout='constrained')
ax.barh([2, 1, 0], [830, 710, 70], left=[0, 30, 650],
        color=[BLUE, ORANGE, PALE], height=.42)
ax.set(yticks=[2, 1, 0], yticklabels=['Search request', 'Search handler', 'Database call'],
       xlabel='Elapsed time (ms)', xticks=[0, 300, 600, 900], xlim=(0, 900), ylim=(-.55, 2.55))
ax.grid(axis='x', color='#e1e6eb', linewidth=.8)
ax.set_axisbelow(True)
ax.tick_params(labelsize=16)
ax.xaxis.label.set_size(16)
ax.spines['left'].set_visible(False)
ax.spines['bottom'].set_color('#a7b8c7')
fig.savefig(ROOT / 'trace-waterfall.pdf', transparent=True)
plt.close(fig)
print('Created three teaching figures from explicit synthetic inputs.')
