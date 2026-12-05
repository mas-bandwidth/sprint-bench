# perfect-100 sweep: the scoring and harness environment on a bench (sourced by the runner scripts).
# The SDK is /opt/nova/sdk or /home/nova/sdk, whichever the bench has; the fleet's env.sh puts its bin first.
P100="$HOME/perfect-100"
for s in /opt/nova/sdk /home/nova/sdk; do [ -f "$s/env.sh" ] && { SDK=$s; . "$s/env.sh"; break; }; done
export SDK
export SPRINT_BENCH_CACHE="$P100/cache"
export COURSIER_CACHE="$P100/cache/coursier"
export SPRINT_BENCH_TOOLCHAINS="$(readlink -f "$SDK")"
export TMPDIR="$P100/tmp"
[ -z "${JUNIT_CONSOLE:-}" ] && for j in "$SDK"/junit-*/junit-platform-console-standalone-*.jar; do [ -f "$j" ] && export JUNIT_CONSOLE="$j"; done
[ -z "${JAVA_HOME:-}" ] && [ -d "$SDK/jdk-21.0.12.1_1" ] && export JAVA_HOME="$SDK/jdk-21.0.12.1_1"
