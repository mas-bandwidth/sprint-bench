#!/usr/bin/env bash
set -euo pipefail
lang=$1
candidate=$2
build=$PWD
# All commands in this file run inside the candidate build sandbox.
cd "$candidate"
go build -tags "schema_leg_${lang}" -o "$build/generator" ./cmd/schema || exit 20
cd "$build"
bridge=()
if [[ $3 == p03-ranged-int ]]; then
  /usr/bin/python3 -I "$candidate/test/conformance/$lang/p03-unit.py" bounds.json || exit 20
  bridge=(Bridge.*)
fi
./generator generate --lang "$lang" --out emitted unit || exit 21
java_cp=()
extra_cp=""
shopt -s nullglob
java_sources=(emitted/*.java)
shopt -u nullglob
if (( ${#java_sources[@]} )); then
  mkdir java-classes
  "$JAVA_HOME/bin/javac" --release 21 -d java-classes "${java_sources[@]}" || exit 22
  java_cp=(-classpath "$build/java-classes")
  extra_cp=":$build/java-classes"
fi
case "$lang" in
  kotlin)
    kotlinc -jvm-target 21 "${java_cp[@]}" emitted/*.kt "${bridge[@]}" -include-runtime -d trial.jar || exit 22 ;;
  scala)
    libs=("$SCALA_COMPILER_LIB"/*.jar)
    cp=$(IFS=:; echo "${libs[*]}")
    "$JAVA_HOME/bin/java" -cp "$cp" dotty.tools.dotc.Main -classpath "$cp$extra_cp" \
      -release 21 -d trial.jar emitted/*.scala "${bridge[@]}" || exit 22 ;;
  *) exit 2 ;;
esac

if [[ -d java-classes ]]; then "$JAVA_HOME/bin/jar" uf trial.jar -C java-classes . || exit 22; fi
