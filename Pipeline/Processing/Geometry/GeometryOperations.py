from Pipeline.Processing.Geometry.GeometryOperationContract import (
    GeometryOperationContract,
)


# Define the shared operation identifiers.
TRIANGULATE_MESH_OPERATION = "TriangulateMesh"
RECALCULATE_NORMALS_OPERATION = "RecalculateNormals"
RECALCULATE_TANGENTS_OPERATION = "RecalculateTangents"
APPLY_TRANSFORM_OPERATION = "ApplyTransform"
WELD_VERTICES_OPERATION = "WeldVertices"
REMOVE_DEGENERATE_GEOMETRY_OPERATION = "RemoveDegenerateGeometry"
REVERSE_FACE_ORIENTATION_OPERATION = "ReverseFaceOrientation"
GENERATE_LOD_OPERATION = "GenerateLOD"


def create_triangulate_mesh_contract():
    """Create the parameter contract for mesh triangulation."""

    # Triangulation uses the source mesh and has no common parameters.
    return GeometryOperationContract(
        operation=TRIANGULATE_MESH_OPERATION,
    )


def create_recalculate_normals_contract():
    """Create the parameter contract for normal recalculation."""

    # Recalculate normals using the mesh's existing smoothing boundaries.
    return GeometryOperationContract(
        operation=RECALCULATE_NORMALS_OPERATION,
    )


def create_recalculate_tangents_contract():
    """Create the parameter contract for tangent recalculation."""

    # Allow the caller to select a UV set.
    # When omitted, the adapter uses its documented default UV set.
    return GeometryOperationContract(
        operation=RECALCULATE_TANGENTS_OPERATION,
        optional_parameters=("uvSetId",),
    )


def create_apply_transform_contract():
    """Create the parameter contract for applying a mesh transform."""

    # Require the transform matrix that will be applied to the mesh.
    return GeometryOperationContract(
        operation=APPLY_TRANSFORM_OPERATION,
        required_parameters=("transformMatrix",),
    )


def create_weld_vertices_contract():
    """Create the parameter contract for welding mesh vertices."""

    # The tolerance is expressed in the pipeline's common length unit: meters.
    # Boundary preservation is optional and defaults to adapter behavior.
    return GeometryOperationContract(
        operation=WELD_VERTICES_OPERATION,
        required_parameters=("tolerance",),
        optional_parameters=("preserveBoundary",),
    )


def create_remove_degenerate_geometry_contract():
    """Create the parameter contract for removing degenerate geometry."""

    # Area tolerance is expressed in square meters.
    # Edge length tolerance is expressed in meters.
    # Both thresholds are optional so adapters can apply documented defaults.
    return GeometryOperationContract(
        operation=REMOVE_DEGENERATE_GEOMETRY_OPERATION,
        optional_parameters=(
            "areaTolerance",
            "edgeLengthTolerance",
        ),
    )


def create_reverse_face_orientation_contract():
    """Create the parameter contract for reversing face orientation."""

    # Reverse face winding without requiring additional operation parameters.
    return GeometryOperationContract(
        operation=REVERSE_FACE_ORIENTATION_OPERATION,
    )


def create_generate_lod_contract():
    """Create the parameter contract for generating a lower-detail mesh."""

    # Require the desired triangle count for the generated LOD.
    # Boundary preservation is an optional reduction constraint.
    return GeometryOperationContract(
        operation=GENERATE_LOD_OPERATION,
        required_parameters=("targetTriangleCount",),
        optional_parameters=("preserveBoundary",),
    )


def create_standard_geometry_operation_contracts():
    """Create all standard geometry operation contracts."""

    # Build a fresh contract for every standard operation.
    # The returned dictionary is keyed by the shared operation identifier.
    return {
        TRIANGULATE_MESH_OPERATION:
            create_triangulate_mesh_contract(),

        RECALCULATE_NORMALS_OPERATION:
            create_recalculate_normals_contract(),

        RECALCULATE_TANGENTS_OPERATION:
            create_recalculate_tangents_contract(),

        APPLY_TRANSFORM_OPERATION:
            create_apply_transform_contract(),

        WELD_VERTICES_OPERATION:
            create_weld_vertices_contract(),

        REMOVE_DEGENERATE_GEOMETRY_OPERATION:
            create_remove_degenerate_geometry_contract(),

        REVERSE_FACE_ORIENTATION_OPERATION:
            create_reverse_face_orientation_contract(),

        GENERATE_LOD_OPERATION:
            create_generate_lod_contract(),
    }