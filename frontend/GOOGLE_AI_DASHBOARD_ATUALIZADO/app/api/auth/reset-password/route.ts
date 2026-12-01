import { NextRequest, NextResponse } from 'next/server';
import {
  normalizeCorporateUsername,
  verifySignedSessionToken,
  isAdminRole,
  resetCorporatePasswordInSupabase,
  CORPORATE_USERS,
} from '@/lib/auth-crypto';

export async function POST(req: NextRequest) {
  try {
    const authHeader = req.headers.get('authorization') || '';
    const token = authHeader.startsWith('Bearer ') ? authHeader.slice(7).trim() : '';

    const adminPayload = verifySignedSessionToken(token);
    if (!adminPayload || !isAdminRole(adminPayload.role)) {
      return NextResponse.json(
        { detail: 'Acesso restrito: apenas Administradores CCO podem redefinir credenciais.' },
        { status: 403 }
      );
    }

    const body = await req.json().catch(() => ({}));
    const rawUsername = typeof body.username === 'string' ? body.username.trim() : '';
    if (!rawUsername) {
      return NextResponse.json(
        { detail: 'Informe o nome de usuário da conta a ser resetada.' },
        { status: 400 }
      );
    }

    const cleanUsername = normalizeCorporateUsername(rawUsername);
    if (!CORPORATE_USERS[cleanUsername]) {
      return NextResponse.json(
        { detail: `Conta corporativa '${rawUsername}' não encontrada.` },
        { status: 404 }
      );
    }

    const resetResult = await resetCorporatePasswordInSupabase(cleanUsername);

    return NextResponse.json(
      {
        ok: true,
        username: cleanUsername,
        supabase_synced: resetResult.ok,
        supabase_warning: resetResult.ok ? undefined : resetResult.error,
        detail: `Senha da conta '${cleanUsername}' redefinida para a credencial padrão corporativa.`,
      },
      { status: 200 }
    );
  } catch {
    return NextResponse.json(
      { detail: 'Erro interno ao processar reset de senha.' },
      { status: 500 }
    );
  }
}
