-- Doors per storey by fire rating, whether contained in the storey or part of something that is
-- (Chapter 91). The entrance doors are parts of the ground floor curtain wall.
WITH located AS (
  SELECT door.ifc_id AS door, rel.RelatingStructure AS storey
  FROM IfcDoor AS door
  JOIN IfcRelContainedInSpatialStructure AS rel
    ON door.ifc_id IN (SELECT value FROM json_each(rel.RelatedElements))
  UNION ALL
  SELECT door.ifc_id, rel.RelatingStructure
  FROM IfcDoor AS door
  JOIN IfcRelAggregates AS parts
    ON door.ifc_id IN (SELECT value FROM json_each(parts.RelatedObjects))
  JOIN IfcRelContainedInSpatialStructure AS rel
    ON parts.RelatingObject IN (SELECT value FROM json_each(rel.RelatedElements))
)
SELECT storey.Name AS storey, COALESCE(fire.value, '(none)') AS fire_rating, COUNT(*) AS doors
FROM located
JOIN IfcBuildingStorey AS storey ON storey.ifc_id = located.storey
LEFT JOIN psets AS fire
  ON fire.ifc_id = located.door AND fire.pset_name = 'Pset_DoorCommon' AND fire.name = 'FireRating'
GROUP BY storey.Name, fire.value
ORDER BY storey.Elevation, fire.value;
