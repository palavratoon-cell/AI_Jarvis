export interface NavItem {
  label: string;
  /** rota interna */
  path: string;
  /** query params (ex.: agente especialista) */
  query?: Record<string, string>;
  /** fase em que a funcionalidade estará disponível; ausente = disponível agora */
  phase?: number;
  /** restrição de acesso */
  requires?: 'admin' | 'audit';
  description?: string;
}

export const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', path: '/dashboard' },
  { label: 'Assistente de IA', path: '/assistant' },
  { label: 'Central de agentes', path: '/agents' },
  { label: 'Base de conhecimento', path: '/p/knowledge-base', phase: 2,
    description: 'Documentos adquiridos, metadados, versões e status de revisão.' },
  { label: 'Biblioteca científica', path: '/p/library', phase: 2,
    description: 'Fontes catalogadas (arXiv, OpenAlex, Crossref, NASA...) e documentos com citações verificáveis.' },
  { label: 'Pesquisa avançada', path: '/p/research', phase: 6,
    description: 'Fluxo de pesquisa assistida com levantamento bibliográfico, hipóteses e relatórios.' },
  { label: 'Code Studio', path: '/p/code-studio', phase: 4,
    description: 'Editor, análise de repositórios, plano de alterações, diff e aprovação humana.' },
  { label: 'Laboratório virtual', path: '/p/lab', phase: 5,
    description: 'Cálculos e simulações controladas com registro de premissas, unidades e limitações.' },
  { label: 'Engenharia de software', path: '/assistant', query: { agent: 'nexus-architect' } },
  { label: 'Engenharia de dados', path: '/assistant', query: { agent: 'nexus-data' } },
  { label: 'Engenharia mecatrônica', path: '/assistant', query: { agent: 'nexus-mech' } },
  { label: 'Engenharia quântica', path: '/assistant', query: { agent: 'nexus-quantum' } },
  { label: 'Engenharia aeronáutica', path: '/assistant', query: { agent: 'nexus-aero' } },
  { label: 'Engenharia espacial', path: '/assistant', query: { agent: 'nexus-space' } },
  { label: 'Robótica', path: '/assistant', query: { agent: 'nexus-robotics' } },
  { label: 'Projetos', path: '/p/projects', phase: 3,
    description: 'Requisitos, decisões arquiteturais, artefatos e versões por projeto.' },
  { label: 'Simulações', path: '/p/simulations', phase: 5,
    description: 'Histórico e resultados de simulações executadas no NEXUS LAB.' },
  { label: 'Grafo de conhecimento', path: '/p/graph', phase: 6,
    description: 'Visualização interativa de entidades, relações e contradições.' },
  { label: 'Central de aprendizado', path: '/p/learning', phase: 7,
    description: 'Aprendizado operacional, avaliações e experimentos supervisionados.' },
  { label: 'Relatórios', path: '/p/reports', phase: 6,
    description: 'Relatórios técnicos e científicos gerados com evidências e limitações.' },
  { label: 'Monitoramento', path: '/p/monitoring', phase: 8,
    description: 'Observabilidade completa: métricas, traços, logs e consumo de CPU/GPU.' },
  { label: 'Administração', path: '/admin/users', requires: 'admin' },
  { label: 'Segurança', path: '/security', requires: 'audit' },
  { label: 'Configurações', path: '/settings' },
];
