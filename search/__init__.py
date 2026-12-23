from .engine import SearchEngine
from .models import Document, SearchResult

# A __all__ változó meghatározza, hogy mely attribútumok legyenek elérhetők a modulból,
# amikor a felhasználó a "from search import *" szintaxist használja.
__all__ = ["Document", "SearchEngine", "SearchResult"]