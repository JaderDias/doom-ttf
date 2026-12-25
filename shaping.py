"""Compile the level into a left-to-right OpenType state machine."""
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import (
    buildCoverage, buildLookup, buildSingleSubstSubtable, buildMultipleSubstSubtable,
    buildLigatureSubstSubtable,
)
from fontTools.ttLib.tables import otTables as ot


def compile_game(font, states, names, move, keys, *, automap=True):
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
    passes = []
    commands = list(keys)
    if automap:
        passes.append(register([buildLigatureSubstSubtable({('m', 'm'): 'resume'})]))
        commands.extend(['m', 'resume'])
    stride = 2 if automap else 1
    frames = []
    overlays = {}
    rules = []
    for i, t in enumerate(states):
        group = [names[t]]
        transitions = {k: names[move(t, k)] for k in keys}
        if automap:
            x, y, d, mask = t
            atlas = 'v' + str(i)
            group.append(atlas)
            overlays[atlas] = ['base'+str(mask), 'ptr'+str((y*19+x)*4+d)]
            transitions.update(m=atlas, resume=names[t])
        frames.extend(group)
        sub = register([buildSingleSubstSubtable(transitions)], extension=True)
        if i == 0:
            initial = sub
        rules.append(context(group, commands, None, sub))

    # Process one command at a time. The preceding glyph has already been
    # rewritten, so this single pass handles any length within the same run.
    # Dispatch by blocks so a command needs at most about 2*sqrt(N)
    # backtrack checks even near the end of the level.
    dispatch = []
    for first in range(0, len(states), 48):
        group = register(rules[first:first + 48], extension=True)
        dispatch.append(context(frames[stride*first:stride*(first+48)], commands, None, group))
    dispatch.append(context(None, commands, None, initial))
    step = register(dispatch, extension=True)
    # Keep the text editable. Give earlier frames zero advance and no ink.
    blank = register([buildSingleSubstSubtable(dict.fromkeys(frames, 'silent'))])
    hide = register([context(None, frames, frames, blank)])
    passes.extend([step, hide])
    if automap:
        passes.append(register([buildMultipleSubstSubtable(overlays)], extension=True))
    table.LookupList.Lookup = lookups
    table.LookupList.LookupCount = len(lookups)
    feature = table.FeatureList.FeatureRecord[0].Feature
    feature.LookupListIndex = passes
    feature.LookupCount = len(feature.LookupListIndex)
