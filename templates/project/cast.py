"""Your cast. P.make(...) builds a puppet; see engine/puppet.py for kinds, hair, outfits and colours."""
import puppet as P

CAST = {
    'you': P.make(kind='child'),
}
