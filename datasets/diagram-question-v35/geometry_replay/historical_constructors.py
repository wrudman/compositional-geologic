import generate_full_dataset_Dec12 as G

native_directed = G.directed

def context_3777(seed, n, t, r, i):
    if i // 5 % 4 == 0:
        return native_directed(seed, n, t, r, i)
    mode = 'straight' if t == 'simple' else 'global_complex'
    if i // 5 % 4 == 1:
        return (G.make_map(seed, mode, n), mode)
    probability = 0 if t == 'simple' and i // 5 % 4 == 2 else 0.17 if t == 'simple' else 0.8
    return (G.oblique(seed, n, 'complex' if probability else 'simple', path_probability=probability), 'independent_oblique')

def context_3801(seed, n, t, r, i):
    if i // 5 % 4 == 0:
        return native_directed(seed, n, t, r, i)
    mode = 'straight' if t == 'simple' else 'global_complex'
    if i // 5 % 4 == 1:
        return (G.make_map(seed, mode, n), mode)
    probability = 0 if t == 'simple' and i // 5 % 4 == 2 else 0.17 if t == 'simple' else 0.8
    return (G.oblique(seed, n, 'complex' if probability else 'simple', path_probability=probability), 'independent_oblique')

def context_3802(seed, n, t, r, i):
    from constructive_oblique_band_layout_Dec15 import make_map
    return (make_map(seed, n, t, r), 'native_oblique_band')

def context_3803(seed, n, t, r, i):
    from constructive_C063_late_found_Dec04 import make_map
    from targeted_native_Dec13 import fixed_n
    return (fixed_n(lambda: make_map(seed, 8, vary_layout=True), n, seed, t), 'native_varied_angles')

def context_3804(seed, n, t, r, i):
    from constructive_corner_angle_walk_Dec15 import make_map
    return (make_map(seed, n), 'native_trimmed_angles')

def context_3823(seed, n, t, r, i):
    from constructive_corner_degree_trials import make_map
    return (make_map(seed, n, t, r), 'nested_corner_cuts')

def context_3828(seed, n, t, r, i):
    from constructive_quad_union_Dec15 import make_map
    return (make_map(seed, n, t, r), 'quad_union')

def context_3829(seed, n, t, r, i):
    from constructive_external_cuts_Dec15 import make_map
    return (make_map(seed, n, t, r), 'external_cuts')

def context_3830(seed, n, t, r, i):
    from constructive_ranked_columns_Dec15 import make_map
    return (make_map(seed, n, t, r), 'ranked_columns')

def context_3832(seed, n, t, r, i):
    from constructive_middle_band_lines_Dec15 import make_map
    return (make_map(seed, n, t, r), 'middle_band_lines')

def context_3833(seed, n, t, r, i):
    from constructive_clipped_walk_Dec15 import make_map
    return (make_map(seed, n, t, r), 'clipped_walk')

def context_3834(seed, n, t, r, i):
    from constructive_three_sector_Dec15 import make_map
    return (make_map(seed, n, t, r), 'three_sector')

def context_3835(seed, n, t, r, i):
    from constructive_union_junctions_Dec15 import make_map
    return (make_map(seed, n, 2.5), 'union_junctions')

def context_3836(seed, n, t, r, i):
    from constructive_union_junctions_Dec15 import make_map
    from targeted_native_Dec13 import fixed_n
    return (fixed_n(lambda: make_map(seed, 14, 2.0), n, seed, t), 'padded_unions')

def context_3838(seed, n, t, r, i):
    from constructive_simple_crossings_Dec15 import make_map
    return (make_map(seed, n, t, r), 'adaptive_oblique')

def context_3780(seed, n, t, r, i):
    cid = r['condition_id']
    p = r['property_level']
    from targeted_native_Dec13 import fixed_n
    if cid == 'C-060':
        from constructive_degree_chain_Dec13 import make_map
        core = n if i // 5 % 2 else min(n, 8)
        return (fixed_n(lambda: make_map(seed, core, t), n, seed, t), 'branched_chain')
    if cid in ('C-009', 'C-098'):
        from constructive_C098_distributed_Dec03 import make_map
        return (make_map(seed, n), 'distributed_contacts')
    if cid == 'C-021':
        from constructive_C021_decagon_Dec04 import make_map
        return (fixed_n(lambda: make_map(seed), n, seed, t), 'decagon_background')
    if cid == 'C-079':
        from constructive_C079_distractor_Nov27 import make_map
        return (fixed_n(lambda: make_map(seed), n, seed, t), 'junction_background')
    if cid == 'C-073':
        from constructive_upper_counts_Dec04 import make_map
        return (make_map(seed, pieces=2, total=2 * p, n=n, varied_turns=True, target_top=0.75), 'boundary_counts')
    return native_directed(seed, n, t, r, i)

def context_3827(seed, n, t, r, i):
    from constructive_staggered_degree_Dec15 import make_map
    return (make_map(seed, n, 2.5), 'staggered_degree')

def context_3826(seed, n, t, r, i):
    from constructive_slanted_degree_Dec15 import make_map
    return (make_map(seed, n, t, r), 'nested_corner_cuts')
