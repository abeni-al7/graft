"""The shapes every lockfile parser produces and the review consumes."""

from dataclasses import dataclass, field

REGISTRY = "https://registry.npmjs.org/"
# Yarn classic records downloads from its mirror of the same registry.
REGISTRY_MIRRORS = (REGISTRY, "https://registry.yarnpkg.com/")


@dataclass(frozen=True, slots=True)
class PackageKey:
    name: str
    version: str

    def __str__(self) -> str:
        return f"{self.name}@{self.version}"


@dataclass(slots=True)
class Package:
    key: PackageKey
    resolved: str | None = None
    integrity: str | None = None
    dev: bool = False
    # "registry" when it comes from registry.npmjs.org, otherwise a short label for where it
    # comes from ("git", "file", "other registry", "workspace"). Only registry packages are
    # ever looked up on the public registry.
    source: str = "registry"

    @property
    def name(self) -> str:
        return self.key.name

    @property
    def version(self) -> str:
        return self.key.version


@dataclass(slots=True)
class Lockfile:
    format: str
    packages: dict[PackageKey, Package] = field(default_factory=dict)
    # Edges from a package to the packages it depends on, resolved to exact versions.
    edges: dict[PackageKey, set[PackageKey]] = field(default_factory=dict)
    # The project's direct dependencies.
    roots: set[PackageKey] = field(default_factory=set)
    # Notes about entries the parser skipped or couldn't resolve.
    notes: list[str] = field(default_factory=list)

    def add(self, package: Package) -> Package:
        existing = self.packages.get(package.key)
        if existing is None:
            self.packages[package.key] = package
            return package
        # The same name@version installed at several paths: it is dev-only only if every
        # copy is.
        existing.dev = existing.dev and package.dev
        return existing

    def link(self, parent: PackageKey, child: PackageKey) -> None:
        if parent != child:
            self.edges.setdefault(parent, set()).add(child)

    def versions_of(self, name: str) -> list[str]:
        return [key.version for key in self.packages if key.name == name]


def classify_source(resolved: str | None) -> str:
    """Where a package was downloaded from, judged by its resolved URL."""
    if not resolved:
        return "registry"
    if resolved.startswith(REGISTRY_MIRRORS):
        return "registry"
    if resolved.startswith(("git+", "git:", "github:")) or "codeload.github.com" in resolved:
        return "git"
    if resolved.startswith(("file:", "link:")):
        return "file"
    if resolved.startswith(("http://", "https://")):
        return "other registry"
    return "other"
