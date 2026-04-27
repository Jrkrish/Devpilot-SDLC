"""
DevPilot Design Compilation & Preview Engine

A comprehensive design system that transforms requirements, user stories,
architecture notes, and review comments into accurate, consistent, and
previewable design artifacts — both functional and technical.

Architecture:
    DesignCompiler (orchestrator)
    ├── DesignSchemaBuilder     → shared design contract
    ├── FunctionalDesignEngine  → user experience model
    ├── TechnicalDesignEngine   → system architecture model
    ├── DiagramGenerator        → Mermaid-compatible diagrams
    ├── DesignPreviewRenderer   → preview-ready outputs
    └── DesignConsistencyChecker→ validation & traceability
"""

from src.dev_pilot.design.models import (
    DesignCompilationOutput,
    FunctionalDesignModel,
    TechnicalDesignModel,
    DesignSchema,
    DesignConsistencyCheck,
    PageDefinition,
    ComponentDefinition,
    UserFlowDefinition,
    DiagramSet,
    ArchitectureModel,
    DataModelEntity,
)
from src.dev_pilot.design.compiler import DesignCompiler
from src.dev_pilot.design.functional_engine import FunctionalDesignEngine
from src.dev_pilot.design.technical_engine import TechnicalDesignEngine
from src.dev_pilot.design.diagram_generator import DiagramGenerator
from src.dev_pilot.design.preview_renderer import DesignPreviewRenderer
from src.dev_pilot.design.consistency_checker import DesignConsistencyChecker

__all__ = [
    "DesignCompiler",
    "FunctionalDesignEngine",
    "TechnicalDesignEngine",
    "DiagramGenerator",
    "DesignPreviewRenderer",
    "DesignConsistencyChecker",
    "DesignCompilationOutput",
    "FunctionalDesignModel",
    "TechnicalDesignModel",
    "DesignSchema",
    "DesignConsistencyCheck",
    "PageDefinition",
    "ComponentDefinition",
    "UserFlowDefinition",
    "DiagramSet",
    "ArchitectureModel",
    "DataModelEntity",
]
