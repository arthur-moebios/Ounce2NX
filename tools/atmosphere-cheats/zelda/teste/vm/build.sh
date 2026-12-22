#!/bin/sh
# zrun: a VM de cheats do Atmosphère (stratosphere/dmnt/source/cheat/impl/dmnt_cheat_vm.cpp e .hpp,
# dmnt_cheat_api.hpp, dmnt_cheat_types.hpp, do código do Atmosphère; copiar para esta pasta) com stratosphere.hpp
# no lugar do resto do sistema e run.cpp para a memória.
set -e; cd "$(dirname "$0")"
g++ -O1 -std=c++20 -w -I. -include stratosphere.hpp run.cpp dmnt_cheat_vm.cpp -o zrun
