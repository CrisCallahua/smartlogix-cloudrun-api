# Looker Studio guía rápida

1. Conecta BigQuery como fuente → selecciona `academy_dataset.enrollments` y `academy_dataset.courses`.
2. Crea una vista combinada (blend) por `course_id = id` para tener el `titulo` en la tabla de matrículas.
3. Gráfico de barras:
   - Dimensión: `titulo`
   - Métrica: `COUNT_DISTINCT(id)` con filtro `estado = "Activo"` o usa un campo calculado `CASE WHEN estado="Activo" THEN 1 ELSE 0 END` con suma.
4. Tarjeta/Indicador:
   - Métrica: `AVG(puntaje)` (puedes agrupar por `titulo` para ver por curso).
5. Publica el dashboard y comparte con tu equipo.
