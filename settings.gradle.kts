pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "udewa"

include(":face")

// Local test tools, when present. None of these ship.
if (file("probe").isDirectory) include(":probe:text", ":probe:weather", ":probe:fixture")
