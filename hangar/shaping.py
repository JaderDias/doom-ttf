"""Compile the level into a left-to-right OpenType state machine."""
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import (
    buildCoverage, buildLookup, buildSingleSubstSubtable, buildMultipleSubstSubtable,
    buildLigatureSubstSubtable,
)
from fontTools.ttLib.tables import otTables as ot


def compile_game(font, states, names, move, keys, *, map_layers, scene_layers):
    order = font.getReverseGlyphMap()
    # Install DFLT/rlig, then supply the lookup objects directly.
    addOpenTypeFeaturesFromString(font, 'feature rlig { sub g0 w by g0; } rlig;')
    table = font['GSUB'].table
    lookups = []

    def register(subtables, extension=False):
        lookups.append(buildLookup(subtables, extension=extension, table='GSUB'))
        return len(lookups) - 1

    def coverage(group):
        return buildCoverage(group, order)

    def context(previous, current, following, index):
        rule = ot.ChainContextSubst()
        rule.Format = 3
        rule.BacktrackCoverage = [coverage(previous)] if previous else []
        rule.InputCoverage = [coverage(current)]
        rule.LookAheadCoverage = [coverage(following)] if following else []
        action = ot.SubstLookupRecord()
        action.SequenceIndex = 0
        action.LookupListIndex = index
        rule.SubstLookupRecord = [action]
        return rule

    # A pair of map taps returns to the same scene.
    pair = register([buildLigatureSubstSubtable({('m', 'm'): 'resume'})])
    commands = [*keys, 'm', 'resume']
    frames = []
    overlays = {}
    rules = []
    for i, t in enumerate(states):
        scene, map_glyph = names[t], 'v' + str(i)
        frames.extend([scene, map_glyph])
        # Keep the transition graph intact across region boundaries. Only
        # the final state needs to expand into visible layers in this face.
        if t in scene_layers:
            overlays[map_glyph] = map_layers[t]
            overlays[scene] = scene_layers[t]
        transitions = {k: names[move(t, k)] for k in keys}
        transitions.update(m=map_glyph, resume=scene)
        sub = register([buildSingleSubstSubtable(transitions)], extension=True)
        if i == 0:
            initial = sub
        rules.append(context([scene, map_glyph], commands, None, sub))

    # Process one command at a time. The preceding glyph has already been
    # rewritten, so this single pass handles any length within the same run.
    # Dispatch by blocks so a command needs at most about 2*sqrt(N)
    # backtrack checks even near the end of the level.
    dispatch = []
    for first in range(0, len(states), 48):
        group = register(rules[first:first + 48], extension=True)
        dispatch.append(context(frames[2*first:2*(first+48)], commands, None, group))
    dispatch.append(context(None, commands, None, initial))
    step = register(dispatch, extension=True)
    # Keep the text editable. Give earlier frames zero advance and no ink.
    blank = register([buildSingleSubstSubtable(dict.fromkeys(frames, 'silent'))])
    hide = register([context(None, frames, frames, blank)])
    overlay = register([buildMultipleSubstSubtable(overlays)], extension=True)
    table.LookupList.Lookup = lookups
    table.LookupList.LookupCount = len(lookups)
    feature = table.FeatureList.FeatureRecord[0].Feature
    feature.LookupListIndex = [pair, step, hide, overlay]
    feature.LookupCount = len(feature.LookupListIndex)
