import { BarChart3, ChevronRight, ClipboardList, Settings, Users } from 'lucide-react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';
import { cardPath, visibleCards, type NavCard } from '@/components/nav';
import { PageHeader } from '@/components/PageHeader';
import { ReviewLine } from '@/features/today/TodayFocus';

const ICONS = { operations: ClipboardList, masters: Users, reports: BarChart3, settings: Settings } satisfies Record<
  NavCard['id'],
  unknown
>;

export function greetingFor(hour: number): string {
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';
}

/** The first page after signing in: what is waiting for you, then the cards. */
export function HomePage() {
  const { user, can } = useAuth();
  const today = new Intl.DateTimeFormat('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date());
  return (
    <div className="mx-auto flex max-w-5xl min-w-0 flex-col gap-8">
      <header>
        <h1 className="text-3xl font-bold">
          {greetingFor(new Date().getHours())}, {user?.first_name || user?.username}
        </h1>
        <p className="text-muted">{today}</p>
      </header>
      <ReviewLine />
      <ul aria-label="Where to go" className="grid gap-5 sm:grid-cols-2">
        {visibleCards(can, user?.role).map((card) => {
          const Icon = ICONS[card.id];
          return (
            <li key={card.id}>
              <Link
                to={cardPath(card.id)}
                className="flex h-full min-h-36 items-center gap-5 rounded-lg border border-line bg-surface p-6 shadow-card hover:border-primary hover:bg-surface-2"
              >
                <span className="flex size-14 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-fg">
                  <Icon className="size-7" aria-hidden />
                </span>
                <span className="min-w-0">
                  <span className="block text-xl font-bold">{card.label}</span>
                  <span className="block text-muted">{card.hint}</span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** One card opened: its sections, one line each. Operations is numbered because it is the order of the day. */
export function MenuPage() {
  const { card: id } = useParams();
  const { user, can } = useAuth();
  const card = visibleCards(can, user?.role).find((c) => c.id === id);
  if (!card) return <Navigate to="/" replace />;
  return (
    <div className="mx-auto flex max-w-3xl min-w-0 flex-col gap-4">
      <PageHeader title={card.label} subtitle={card.hint} />
      <ol aria-label={`${card.label} sections`} className="flex flex-col gap-2">
        {card.sections.map((s, i) => (
          <li key={s.label}>
            <Link
              to={s.screens[0]!.to}
              className="flex min-h-[60px] items-center gap-4 rounded-lg border border-line bg-surface px-5 py-1.5 shadow-card hover:border-primary hover:bg-surface-2"
            >
              {card.id === 'operations' && (
                <span aria-hidden className="num flex size-9 shrink-0 items-center justify-center rounded-full bg-primary font-bold text-primary-fg">
                  {i + 1}
                </span>
              )}
              <span className="min-w-0 flex-1">
                <span className="block text-lg font-semibold">{s.label}</span>
                <span className="block text-sm text-muted">{s.hint}</span>
              </span>
              <ChevronRight className="size-5 shrink-0 text-muted" aria-hidden />
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}
