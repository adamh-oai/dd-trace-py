import sys
import traceback


_DDTRACE_MODULE = "ddtrace"
_INIT_MODULE = "oai_ddtrace_init"


class _OaiDdtraceInitFinder:
    def __init__(self):
        self._importing_init = False

    def find_spec(self, fullname, path=None, target=None):
        if fullname != _DDTRACE_MODULE:
            return None

        if self._importing_init:
            raise ImportError("{} imported {} recursively".format(_INIT_MODULE, _DDTRACE_MODULE))

        self._importing_init = True
        try:
            init_module = sys.modules.get(_INIT_MODULE)
            init_spec = getattr(init_module, "__spec__", None)
            if getattr(init_spec, "_initializing", False):
                raise ImportError("{} is only partially initialized".format(_INIT_MODULE))
            __import__(_INIT_MODULE)
        except Exception:
            print(
                "Failed to import {} before {}:".format(_INIT_MODULE, _DDTRACE_MODULE),
                file=sys.stderr,
            )
            traceback.print_exc()
        finally:
            self._importing_init = False
            try:
                sys.meta_path.remove(self)
            except ValueError:
                pass

        # Let the remaining meta path finders load ddtrace normally.
        return None


if _DDTRACE_MODULE in sys.modules:
    print(
        "Failed to install the {} import hook: {} is already imported".format(_INIT_MODULE, _DDTRACE_MODULE),
        file=sys.stderr,
    )
else:
    sys.meta_path.insert(0, _OaiDdtraceInitFinder())
