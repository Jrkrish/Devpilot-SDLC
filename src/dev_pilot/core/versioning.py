"""
Artifact Versioning System
Manages versioning across Git, HuggingFace, and Jira with full traceability.
"""

import hashlib
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class VersionType(Enum):
    SEMANTIC = "semantic"  # 1.0.0
    DATE_BASED = "date"    # 2024.01.15
    BUILD_NUMBER = "build" # build-123
    COMMIT_HASH = "hash"   # abc1234


@dataclass
class SemanticVersion:
    """Semantic versioning (major.minor.patch)"""
    major: int
    minor: int
    patch: int
    prerelease: Optional[str] = None
    build_metadata: Optional[str] = None
    
    def __str__(self) -> str:
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        if self.build_metadata:
            version += f"+{self.build_metadata}"
        return version
    
    @classmethod
    def parse(cls, version_str: str) -> "SemanticVersion":
        """Parse a semantic version string"""
        pattern = r"^(\d+)\.(\d+)\.(\d+)(?:-([a-zA-Z0-9.-]+))?(?:\+([a-zA-Z0-9.-]+))?$"
        match = re.match(pattern, version_str)
        if not match:
            raise ValueError(f"Invalid semantic version: {version_str}")
        
        return cls(
            major=int(match.group(1)),
            minor=int(match.group(2)),
            patch=int(match.group(3)),
            prerelease=match.group(4),
            build_metadata=match.group(5),
        )
    
    def bump_major(self) -> "SemanticVersion":
        return SemanticVersion(self.major + 1, 0, 0)
    
    def bump_minor(self) -> "SemanticVersion":
        return SemanticVersion(self.major, self.minor + 1, 0)
    
    def bump_patch(self) -> "SemanticVersion":
        return SemanticVersion(self.major, self.minor, self.patch + 1)


@dataclass
class ArtifactVersion:
    """A versioned artifact with full traceability"""
    artifact_id: str
    version: str
    version_type: VersionType
    created_at: datetime
    
    # Git info
    git_commit: Optional[str] = None
    git_tag: Optional[str] = None
    git_branch: Optional[str] = None
    git_repo: Optional[str] = None
    
    # HuggingFace info
    hf_space_id: Optional[str] = None
    hf_revision: Optional[str] = None
    hf_model_version: Optional[str] = None
    
    # Jira info
    jira_epic: Optional[str] = None
    jira_issues: List[str] = field(default_factory=list)
    jira_release: Optional[str] = None
    
    # Content hash for integrity
    content_hash: Optional[str] = None
    
    # Deployment info
    deployment_id: Optional[str] = None
    environment: Optional[str] = None
    deployed_at: Optional[datetime] = None
    deployed_url: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "version": self.version,
            "version_type": self.version_type.value,
            "created_at": self.created_at.isoformat(),
            "git": {
                "commit": self.git_commit,
                "tag": self.git_tag,
                "branch": self.git_branch,
                "repo": self.git_repo,
            },
            "huggingface": {
                "space_id": self.hf_space_id,
                "revision": self.hf_revision,
                "model_version": self.hf_model_version,
            },
            "jira": {
                "epic": self.jira_epic,
                "issues": self.jira_issues,
                "release": self.jira_release,
            },
            "content_hash": self.content_hash,
            "deployment": {
                "id": self.deployment_id,
                "environment": self.environment,
                "deployed_at": self.deployed_at.isoformat() if self.deployed_at else None,
                "url": self.deployed_url,
            },
            "metadata": self.metadata,
        }


@dataclass
class VersionMapping:
    """Maps versions across platforms"""
    internal_version: str
    git_tag: Optional[str] = None
    hf_version: Optional[str] = None
    jira_release: Optional[str] = None
    docker_tag: Optional[str] = None


class ArtifactVersioningService:
    """
    Manages artifact versioning with cross-platform traceability.
    """
    
    def __init__(self):
        self._versions: Dict[str, List[ArtifactVersion]] = {}
        self._mappings: Dict[str, VersionMapping] = {}
        self._current_versions: Dict[str, str] = {}
    
    def create_version(
        self,
        artifact_id: str,
        version_type: VersionType = VersionType.SEMANTIC,
        initial_version: Optional[str] = None,
        jira_epic: Optional[str] = None,
    ) -> ArtifactVersion:
        """Create a new version for an artifact"""
        if initial_version:
            version = initial_version
        else:
            version = self._generate_version(artifact_id, version_type)
        
        artifact = ArtifactVersion(
            artifact_id=artifact_id,
            version=version,
            version_type=version_type,
            created_at=datetime.utcnow(),
            jira_epic=jira_epic,
        )
        
        if artifact_id not in self._versions:
            self._versions[artifact_id] = []
        
        self._versions[artifact_id].append(artifact)
        self._current_versions[artifact_id] = version
        
        return artifact
    
    def bump_version(
        self,
        artifact_id: str,
        bump_type: str = "patch",  # major, minor, patch
    ) -> ArtifactVersion:
        """Bump the version of an artifact"""
        current = self._current_versions.get(artifact_id)
        if not current:
            return self.create_version(artifact_id)
        
        try:
            sem_ver = SemanticVersion.parse(current)
            if bump_type == "major":
                new_ver = sem_ver.bump_major()
            elif bump_type == "minor":
                new_ver = sem_ver.bump_minor()
            else:
                new_ver = sem_ver.bump_patch()
            
            return self.create_version(
                artifact_id,
                VersionType.SEMANTIC,
                str(new_ver),
            )
        except ValueError:
            # Not a semantic version, create a new one
            return self.create_version(artifact_id)
    
    def tag_with_git(
        self,
        artifact_id: str,
        version: str,
        git_commit: str,
        git_tag: str,
        git_repo: str,
        git_branch: str = "main",
    ) -> ArtifactVersion:
        """Associate a version with git info"""
        artifact = self._get_version(artifact_id, version)
        if not artifact:
            raise ValueError(f"Version {version} not found for {artifact_id}")
        
        artifact.git_commit = git_commit
        artifact.git_tag = git_tag
        artifact.git_repo = git_repo
        artifact.git_branch = git_branch
        
        # Update mapping
        self._update_mapping(version, git_tag=git_tag)
        
        return artifact
    
    def tag_with_huggingface(
        self,
        artifact_id: str,
        version: str,
        hf_space_id: Optional[str] = None,
        hf_revision: Optional[str] = None,
        hf_model_version: Optional[str] = None,
    ) -> ArtifactVersion:
        """Associate a version with HuggingFace info"""
        artifact = self._get_version(artifact_id, version)
        if not artifact:
            raise ValueError(f"Version {version} not found for {artifact_id}")
        
        artifact.hf_space_id = hf_space_id
        artifact.hf_revision = hf_revision
        artifact.hf_model_version = hf_model_version
        
        # Update mapping
        self._update_mapping(version, hf_version=hf_revision or hf_model_version)
        
        return artifact
    
    def tag_with_jira(
        self,
        artifact_id: str,
        version: str,
        jira_release: str,
        jira_issues: Optional[List[str]] = None,
    ) -> ArtifactVersion:
        """Associate a version with Jira release info"""
        artifact = self._get_version(artifact_id, version)
        if not artifact:
            raise ValueError(f"Version {version} not found for {artifact_id}")
        
        artifact.jira_release = jira_release
        if jira_issues:
            artifact.jira_issues = jira_issues
        
        # Update mapping
        self._update_mapping(version, jira_release=jira_release)
        
        return artifact
    
    def mark_deployed(
        self,
        artifact_id: str,
        version: str,
        deployment_id: str,
        environment: str,
        deployed_url: Optional[str] = None,
    ) -> ArtifactVersion:
        """Mark a version as deployed"""
        artifact = self._get_version(artifact_id, version)
        if not artifact:
            raise ValueError(f"Version {version} not found for {artifact_id}")
        
        artifact.deployment_id = deployment_id
        artifact.environment = environment
        artifact.deployed_at = datetime.utcnow()
        artifact.deployed_url = deployed_url
        
        return artifact
    
    def compute_content_hash(
        self,
        artifact_id: str,
        version: str,
        content: bytes,
    ) -> str:
        """Compute and store content hash for integrity verification"""
        artifact = self._get_version(artifact_id, version)
        if not artifact:
            raise ValueError(f"Version {version} not found for {artifact_id}")
        
        content_hash = hashlib.sha256(content).hexdigest()
        artifact.content_hash = content_hash
        
        return content_hash
    
    def get_version_history(
        self,
        artifact_id: str,
        limit: int = 10,
    ) -> List[ArtifactVersion]:
        """Get version history for an artifact"""
        versions = self._versions.get(artifact_id, [])
        return versions[-limit:]
    
    def get_current_version(
        self,
        artifact_id: str,
    ) -> Optional[ArtifactVersion]:
        """Get the current (latest) version"""
        versions = self._versions.get(artifact_id, [])
        return versions[-1] if versions else None
    
    def get_deployed_versions(
        self,
        artifact_id: str,
        environment: Optional[str] = None,
    ) -> List[ArtifactVersion]:
        """Get all deployed versions, optionally filtered by environment"""
        versions = self._versions.get(artifact_id, [])
        deployed = [v for v in versions if v.deployment_id]
        
        if environment:
            deployed = [v for v in deployed if v.environment == environment]
        
        return deployed
    
    def find_by_git_commit(
        self,
        git_commit: str,
    ) -> List[ArtifactVersion]:
        """Find all versions associated with a git commit"""
        results = []
        for versions in self._versions.values():
            for v in versions:
                if v.git_commit == git_commit:
                    results.append(v)
        return results
    
    def find_by_jira_epic(
        self,
        jira_epic: str,
    ) -> List[ArtifactVersion]:
        """Find all versions associated with a Jira epic"""
        results = []
        for versions in self._versions.values():
            for v in versions:
                if v.jira_epic == jira_epic:
                    results.append(v)
        return results
    
    def get_version_mapping(
        self,
        version: str,
    ) -> Optional[VersionMapping]:
        """Get cross-platform version mapping"""
        return self._mappings.get(version)
    
    def generate_changelog(
        self,
        artifact_id: str,
        from_version: str,
        to_version: str,
    ) -> Dict[str, Any]:
        """Generate a changelog between two versions"""
        versions = self._versions.get(artifact_id, [])
        
        from_idx = None
        to_idx = None
        
        for i, v in enumerate(versions):
            if v.version == from_version:
                from_idx = i
            if v.version == to_version:
                to_idx = i
        
        if from_idx is None or to_idx is None:
            return {"error": "Version not found"}
        
        changed_versions = versions[from_idx + 1:to_idx + 1]
        
        jira_issues = set()
        for v in changed_versions:
            jira_issues.update(v.jira_issues)
        
        return {
            "from_version": from_version,
            "to_version": to_version,
            "versions": [v.version for v in changed_versions],
            "jira_issues": list(jira_issues),
            "git_commits": [v.git_commit for v in changed_versions if v.git_commit],
        }
    
    def _generate_version(
        self,
        artifact_id: str,
        version_type: VersionType,
    ) -> str:
        """Generate a new version based on type"""
        if version_type == VersionType.SEMANTIC:
            current = self._current_versions.get(artifact_id)
            if current:
                try:
                    sem_ver = SemanticVersion.parse(current)
                    return str(sem_ver.bump_patch())
                except ValueError:
                    pass
            return "0.1.0"
        
        elif version_type == VersionType.DATE_BASED:
            return datetime.utcnow().strftime("%Y.%m.%d")
        
        elif version_type == VersionType.BUILD_NUMBER:
            versions = self._versions.get(artifact_id, [])
            return f"build-{len(versions) + 1}"
        
        elif version_type == VersionType.COMMIT_HASH:
            import uuid
            return uuid.uuid4().hex[:7]
        
        return "0.1.0"
    
    def _get_version(
        self,
        artifact_id: str,
        version: str,
    ) -> Optional[ArtifactVersion]:
        """Get a specific version"""
        versions = self._versions.get(artifact_id, [])
        for v in versions:
            if v.version == version:
                return v
        return None
    
    def _update_mapping(
        self,
        version: str,
        git_tag: Optional[str] = None,
        hf_version: Optional[str] = None,
        jira_release: Optional[str] = None,
        docker_tag: Optional[str] = None,
    ):
        """Update version mapping"""
        if version not in self._mappings:
            self._mappings[version] = VersionMapping(internal_version=version)
        
        mapping = self._mappings[version]
        if git_tag:
            mapping.git_tag = git_tag
        if hf_version:
            mapping.hf_version = hf_version
        if jira_release:
            mapping.jira_release = jira_release
        if docker_tag:
            mapping.docker_tag = docker_tag


# Singleton instance
versioning = ArtifactVersioningService()
