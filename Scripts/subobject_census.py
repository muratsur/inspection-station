"""One census of a blueprint's component tree, so component counts mean the same thing everywhere.

`k2_gather_subobject_data_for_blueprint` is not a component count: for nearly every part it returns a
template and a generated-class instance, both resolving to the same object path, so the car's 146
parts come back as 290 handles. Measured identical on a freshly duplicated asset, on the saved copy,
and on a copy loaded in a clean process, so the doubling belongs to the gather, not to duplication.
Key by name to get the achievable list.
"""
import collections
from collections import namedtuple
import unreal as u

SUB = u.get_engine_subsystem(u.SubobjectDataSubsystem)
FUN = u.SubobjectDataBlueprintFunctionLibrary

Report = namedtuple("Report", "label handle_count ctx names by_name repeated repeated_objects "
                              "classes packages")


def _collect(bp):
    if bp is None:
        raise ValueError("census of an asset that did not load")
    handles = SUB.k2_gather_subobject_data_for_blueprint(bp)
    rows = []
    for handle in handles:
        data = FUN.get_data(handle)
        obj = FUN.get_object(data)
        rows.append((str(FUN.get_variable_name(data)),
                     obj.get_path_name() if obj else "<none>",
                     obj.get_class().get_name() if obj else "<none>"))
    return handles, rows


def unique_handles(bp):
    """name -> handle, first occurrence wins; the repeat resolves to the same object."""
    handles, rows = _collect(bp)
    by_name = {}
    for handle, row in zip(handles, rows):
        by_name.setdefault(row[0], handle)
    return by_name


def census(bp, label):
    """Print the tree census and return it as a Report."""
    handles, rows = _collect(bp)
    names = collections.Counter(row[0] for row in rows)
    paths = collections.Counter(row[1] for row in rows)
    repeated = sorted((name, count) for name, count in names.items() if count > 1)
    repeated_objects = sorted((path, count) for path, count in paths.items() if count > 1)
    classes = collections.Counter(row[2] for row in rows)
    packages = collections.Counter(row[1].split(".")[0] for row in rows)
    by_name = {}
    for handle, row in zip(handles, rows):
        by_name.setdefault(row[0], handle)
    print("CENSUS %s handles=%d unique_names=%d repeated_names=%d repeated_objects=%d "
          "classes=%s packages=%s" % (label, len(rows), len(names), len(repeated),
                                      len(repeated_objects), dict(classes.most_common(3)),
                                      dict(packages.most_common(3))))
    if repeated:
        print("CENSUS_REPEATED %s %s" % (label, repeated[:6]))
    if repeated_objects:
        print("CENSUS_SAME_OBJECT %s %s"
              % (label, [path.rsplit("/", 1)[-1] for path, _ in repeated_objects][:4]))
    return Report(label, len(rows), handles[0] if handles else None, set(names), by_name,
                  repeated, repeated_objects, classes, packages)
