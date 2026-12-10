import type { Metadata } from 'next';
import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';
import Link from 'next/link';
import { WORKSPACE_AUTH_TIMEOUT_MS } from '../../lib/api-origin';
import type { WorkspaceUser } from '../../store/auth';
import WorkspaceShell from './workspace-shell';

export const metadata: Metadata = { robots: { index: false, follow: false } };

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const cookie = (await cookies()).get('neurostack_session');
  if (!cookie) redirect('/login');

  const backend = (process.env.NEUROSTACK_BACKEND_URL || 'http://127.0.0.1:8000/api').replace(/\/+$/, '');
  let response: Response | undefined;
  try {
    response = await fetch(backend + '/auth/me', {
      headers: { Cookie: `neurostack_session=${encodeURIComponent(cookie.value)}` },
      cache: 'no-store',
      signal: AbortSignal.timeout(WORKSPACE_AUTH_TIMEOUT_MS),
    });
  } catch {
    // A backend outage must not display protected content.
  }
  if (response?.status === 401) redirect('/login');
  if (!response?.ok) {
    return (
      <main className="p-8">
        <h1 className="text-2xl">Workspace temporarily unavailable</h1>
        <p className="mt-3">We couldn’t verify your session. Try opening the workspace again shortly.</p>
        <form method="get" className="mt-5">
          <button type="submit" className="underline">Try again</button>
        </form>
        <Link href="/platform" className="mt-3 inline-block underline">View the public site</Link>
      </main>
    );
  }

  const user: WorkspaceUser = await response.json();
  return <WorkspaceShell initialUser={user}>{children}</WorkspaceShell>;
}
