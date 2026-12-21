# beat(n) then shot(cue, spec): cue None = the beat starts, a word of the beat, or a fraction of it.
VD = ('village', 'day')

beat(0)
shot(None, W(VD, 'wide 0,2,1.2 0 8', A('you', 0, 1.0, 'idle/smile'), move='push'))
shot('six', W(VD, 'close you 0 3', A('you', 0, 1.0, 'think/curious'), move='punch', label='Age 6'))
beat(1)
shot(None, W(VD, 'mid you 6 4', A('you', 0, 1.0, 'point/determined'), move='push', big='What if?'))
beat(2)
shot(None, W(('village', 'morning'), 'full you 0 8', A('you', 0, 1.0, 'idle/determined', walk=(-1.6, 1.0)), move='push'))
beat(3)
shot(None, W(('village', 'morning'), 'close you 0 3', A('you', 0, 1.0, 'cheer/laugh'), move='punch', fx=['confetti']))
