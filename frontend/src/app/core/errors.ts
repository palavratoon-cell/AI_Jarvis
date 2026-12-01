import { HttpErrorResponse } from '@angular/common/http';
import { Problem } from './models';

/** Converte erros HTTP em mensagem legível sem expor detalhes internos. */
export function errorMessage(err: unknown): string {
  if (err instanceof HttpErrorResponse) {
    if (err.status === 0) return 'Não foi possível conectar ao servidor.';
    if (err.status === 429) return 'Muitas requisições. Aguarde um minuto e tente novamente.';
    const p = err.error as Problem | null;
    if (p?.fields) return Object.values(p.fields).join(' ');
    if (p?.detail) return p.detail;
    if (err.status === 403) return 'Você não tem permissão para esta operação.';
  }
  return 'Ocorreu um erro inesperado.';
}
