import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

fig, ax = plt.subplots(figsize=(14, 10))

# Agent positions (x-coordinates)
agents = {
    'User': 1,
    'API Gateway': 2.5,
    'Orchestrator': 4,
    'BA Agent': 5.5,
    'Architect': 7,
    'Developer': 8.5,
    'QA Agent': 10,
    'DevOps': 11.5
}

# Colors for agents
agent_colors = {
    'User': '#3498db',
    'API Gateway': '#9b59b6',
    'Orchestrator': '#e74c3c',
    'BA Agent': '#2ecc71',
    'Architect': '#f39c12',
    'Developer': '#1abc9c',
    'QA Agent': '#e91e63',
    'DevOps': '#00bcd4'
}

# Draw agent boxes at top
for agent, x in agents.items():
    box = FancyBboxPatch((x-0.4, 9.2), 0.8, 0.6, 
                          boxstyle="round,pad=0.05", 
                          facecolor=agent_colors[agent], 
                          edgecolor='black', linewidth=1.5)
    ax.add_patch(box)
    ax.text(x, 9.5, agent.replace(' ', '\n'), ha='center', va='center', 
            fontsize=7, fontweight='bold', color='white')

# Draw vertical lifelines
for agent, x in agents.items():
    ax.plot([x, x], [0.5, 9.2], '--', color='gray', linewidth=1, alpha=0.7)

# Sequence messages (y decreases as flow progresses)
messages = [
    (8.8, 'User', 'API Gateway', 'POST /api/v1/sdlc/start', '#3498db'),
    (8.4, 'API Gateway', 'Orchestrator', 'Initialize Workflow', '#9b59b6'),
    (8.0, 'Orchestrator', 'BA Agent', 'Generate User Stories', '#e74c3c'),
    (7.6, 'BA Agent', 'Orchestrator', 'Return Stories', '#2ecc71'),
    (7.2, 'Orchestrator', 'User', 'HITL: Review Stories', '#e74c3c'),
    (6.8, 'User', 'Orchestrator', 'Approved', '#3498db'),
    (6.4, 'Orchestrator', 'Architect', 'Create Design Docs', '#e74c3c'),
    (6.0, 'Architect', 'Orchestrator', 'Return Design', '#f39c12'),
    (5.6, 'Orchestrator', 'User', 'HITL: Review Design', '#e74c3c'),
    (5.2, 'User', 'Orchestrator', 'Approved', '#3498db'),
    (4.8, 'Orchestrator', 'Developer', 'Generate Code', '#e74c3c'),
    (4.4, 'Developer', 'Orchestrator', 'Return Code', '#1abc9c'),
    (4.0, 'Orchestrator', 'QA Agent', 'Code Review', '#e74c3c'),
    (3.6, 'QA Agent', 'Orchestrator', 'Review Comments', '#e91e63'),
    (3.2, 'Orchestrator', 'User', 'HITL: Review Code', '#e74c3c'),
    (2.8, 'User', 'Orchestrator', 'Approved', '#3498db'),
    (2.4, 'Orchestrator', 'QA Agent', 'Generate Test Cases', '#e74c3c'),
    (2.0, 'QA Agent', 'Orchestrator', 'Return Tests', '#e91e63'),
    (1.6, 'Orchestrator', 'DevOps', 'Deploy Application', '#e74c3c'),
    (1.2, 'DevOps', 'Orchestrator', 'Deployment Complete', '#00bcd4'),
    (0.8, 'Orchestrator', 'API Gateway', 'Workflow Complete', '#e74c3c'),
]

# Draw arrows for messages
for y, src, dst, msg, color in messages:
    x1 = agents[src]
    x2 = agents[dst]
    
    # Arrow direction
    if x1 < x2:
        ax.annotate('', xy=(x2-0.1, y), xytext=(x1+0.1, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.5))
        ax.text((x1+x2)/2, y+0.12, msg, ha='center', va='bottom', fontsize=6, 
                color='black', style='italic')
    else:
        ax.annotate('', xy=(x2+0.1, y), xytext=(x1-0.1, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.5, linestyle='--'))
        ax.text((x1+x2)/2, y+0.12, msg, ha='center', va='bottom', fontsize=6, 
                color='black', style='italic')

# Add activation boxes (processing periods)
activations = [
    ('Orchestrator', 8.4, 0.8),
    ('BA Agent', 8.0, 7.6),
    ('Architect', 6.4, 6.0),
    ('Developer', 4.8, 4.4),
    ('QA Agent', 4.0, 3.6),
    ('QA Agent', 2.4, 2.0),
    ('DevOps', 1.6, 1.2),
]

for agent, y_start, y_end in activations:
    x = agents[agent]
    rect = plt.Rectangle((x-0.08, y_end), 0.16, y_start-y_end, 
                          facecolor=agent_colors[agent], alpha=0.3, edgecolor='black')
    ax.add_patch(rect)

# Title and labels
ax.set_title('SDLC Multi-Agent Workflow Sequence Diagram', fontsize=14, fontweight='bold', pad=20)
ax.set_xlim(0, 12.5)
ax.set_ylim(0, 10)
ax.axis('off')

# Legend
legend_elements = [mpatches.Patch(facecolor=color, label=agent, edgecolor='black') 
                   for agent, color in agent_colors.items()]
ax.legend(handles=legend_elements, loc='lower right', fontsize=7, ncol=2, 
          title='Agents', title_fontsize=8)

plt.tight_layout()
plt.savefig('paper/sequence_diagram.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.show()

print("Sequence diagram saved to paper/sequence_diagram.png")
