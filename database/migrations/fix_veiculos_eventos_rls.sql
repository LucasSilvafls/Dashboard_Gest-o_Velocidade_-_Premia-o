-- ============================================================================
-- Correção de Políticas RLS (Row-Level Security) para Vínculo Placa x Categoria
-- Projeto: Dashboard de Velocidades & Telemetria CSG
--
-- Problema corrigido:
--   A tabela `veiculos` permitia apenas SELECT/INSERT, bloqueando UPDATE (erro
--   42501 / "new row violates row-level security policy") e DELETE no Painel Admin.
--   A tabela `eventos_telemetria` também não possuía política UPDATE para propagar
--   a nova categoria da placa aos registros históricos já gravados.
--
-- Como aplicar:
--   Cole e execute este script no Supabase Dashboard -> SQL Editor -> Run.
-- ============================================================================

-- 1. Garantir políticas de UPDATE e DELETE em `public.veiculos`
ALTER TABLE public.veiculos ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Permitir atualizacao de veiculos pelo painel admin" ON public.veiculos;
CREATE POLICY "Permitir atualizacao de veiculos pelo painel admin"
  ON public.veiculos
  FOR UPDATE
  TO anon, authenticated
  USING (true)
  WITH CHECK (true);

DROP POLICY IF EXISTS "Permitir exclusao de veiculos pelo painel admin" ON public.veiculos;
CREATE POLICY "Permitir exclusao de veiculos pelo painel admin"
  ON public.veiculos
  FOR DELETE
  TO anon, authenticated
  USING (true);

-- 2. Garantir política de UPDATE em `public.eventos_telemetria` (para propagação de categoria por placa)
ALTER TABLE public.eventos_telemetria ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Permitir atualizacao de categoria em eventos_telemetria" ON public.eventos_telemetria;
CREATE POLICY "Permitir atualizacao de categoria em eventos_telemetria"
  ON public.eventos_telemetria
  FOR UPDATE
  TO anon, authenticated
  USING (true)
  WITH CHECK (true);

-- 3. Sincronização inicial: alinha registros históricos de `eventos_telemetria`
--    com a categoria oficial cadastrada em `veiculos`
UPDATE public.eventos_telemetria AS e
SET categoria = v.categoria
FROM public.veiculos AS v
WHERE UPPER(REGEXP_REPLACE(e.placa, '[^A-Za-z0-9]', '', 'g')) = UPPER(REGEXP_REPLACE(v.placa, '[^A-Za-z0-9]', '', 'g'))
  AND COALESCE(e.categoria, '') IS DISTINCT FROM v.categoria;
