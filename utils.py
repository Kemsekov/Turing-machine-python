from machine import TuringMachine
import copy
import random
import string
from typing import Dict, List, Tuple, Generator, Optional

def random_name(length: int): return ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(length))

def get_renamed_quads(m : TuringMachine,ignore_states: List[str]=[],postfix=None):
    """Returns renamed quads of given turing machine, by assigning (random if None)postfix to states. Will not rename states passed in `ignore_states`"""
    postfix = "_"+random_name(4) if postfix is None else postfix

    def rename(state):
        if state in ignore_states: return state
        return state+postfix
    
    m_quads = [f"{rename(q.state)} {q.condition} {q.action} {rename(q.new_state)}" for q in m.quadruples]
    return m_quads

def concat_machines(m : TuringMachine, halt_state_map : List[Tuple[str,TuringMachine]]):
    """Composes multiple Turing machines by chaining execution through halt states.
    
    Creates a composite Turing machine where specified halt states of the primary machine `m`
    trigger execution of secondary machines. When `m` reaches a halt state mapped in `halt_state_map`,
    execution continues with the corresponding secondary machine starting from that state.
    
    Args:
        m: Primary Turing machine whose halt states will be extended
        halt_state_map: Mapping of halt states to secondary machines. Each tuple contains:
            - halt_state_name: Name of a halt state in `m` to override
            - secondary_machine: Turing machine to execute when `m` halts in this state
    
    Returns:
        New TuringMachine instance representing the composed system
    
    Raises:
        AssertionError: If any halt_state_name in the mapping is not a valid halt state of `m`
    
    Composition Process:
    1. State Renaming:
        - Primary machine states are renamed with postfix "_" (except unmapped halt states and initial state)
        - Secondary machines get unique postfixes ("_1", "_2", etc.) except for connection points
    2. Transition Rewiring:
        - For each mapped halt state `h`:
            a. The initial state of the secondary machine is replaced with `h_`
            b. All transitions targeting the secondary machine's initial state are redirected to `h_`
    3. Halt State Handling:
        - Unmapped halt states from `m` remain as terminal halt states
        - Secondary machines retain their original halt states (renamed appropriately)
    """
    expected_keys = set(m.halt_state)
    true_keys = set([q[0] for q in halt_state_map])
    assert true_keys.issubset(expected_keys), "halt_state_map keys must be subset of all halt states of machine m"
    
    # halting states that is not listed in mapping 
    m_halts = list(expected_keys.difference(true_keys))
    
    init_postfix = "_"
    # rename all states except for 
    quads = get_renamed_quads(m,ignore_states=m_halts+[m.initial_state],postfix=init_postfix)
    
    for i,(halt_state,machine) in enumerate(halt_state_map):
        halt_state=halt_state+init_postfix
        # replace all initial_states of machine with halt state of m
        m_quads = copy.deepcopy(machine.quadruples)
        for q in m_quads:
            if q.state==machine.initial_state:
                q.state = halt_state
            if q.new_state==machine.initial_state:
                q.new_state = halt_state
        
        machine = TuringMachine([str(q) for q in m_quads],initial_state=halt_state,halt_state=machine.halt_state)
        # rename all stuff
        machine_quads = get_renamed_quads(machine,ignore_states=[halt_state],postfix=f"_{i+1}")
        
        quads.extend(machine_quads)
    
    return TuringMachine(quads)
