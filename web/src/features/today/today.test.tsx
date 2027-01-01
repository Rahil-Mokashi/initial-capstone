import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { session } from '@/api/session';
import { openAs } from '@/test/harness';
import { json } from '@/test/mockApi';

beforeEach(() => session.set(null));
afterEach(() => {
  vi.unstubAllGlobals();
  delete window.pperp;
});

const figures = 'Today’s Figures';

describe('Today, by role', () => {
  it('puts what needs the owner first, and the rest one tap away under More', async () => {
    await openAs(
      ['check.view', 'shift.view', 'credit.view'],
      '/today',
      figures,
      {
        'GET /api/checks': () =>
          json(200, {
            day: '2026-10-12',
            summary: { total: 18, passed: 17, warned: 0, failed: 1 },
            results: [
              {
                id: 'r1',
                key: 'k',
                scope_type: 'day',
                scope_id: 'd',
                business_date: '2026-10-12',
                area: 'Cash',
                sentence: 'Shift 1: payment modes add up to the shift total',
                expected: '100.00',
                actual: '90.00',
                difference: '-10.00',
                unit: 'rs',
                status: 'fail',
                links: [],
                run_at: '2026-10-12T10:00:00Z',
                explanations: [],
              },
            ],
          }),
        'GET /api/dashboard/summary': () =>
          json(200, { open_shifts_count: 1, open_shift_labels: ['Morning'] }),
        'GET /api/credit/chase': () =>
          json(200, [
            {
              customer_id: 'c2',
              name: 'B',
              reason: 'promise',
              detail: 'Promised to pay today',
              promised_date: '2026-10-12',
              promised_amount: '5000.00',
              balance: '9000.00',
              follow_up_id: 'f1',
            },
          ]),
        'GET /api/credit/accounts': () =>
          json(200, [
            {
              customer_id: 'c1',
              customer: 'A',
              credit_limit: '1000.00',
              outstanding: '0.10',
              overdue: false,
              payment_due_days: 30,
            },
            {
              customer_id: 'c2',
              customer: 'B',
              credit_limit: '1000.00',
              outstanding: '0.20',
              overdue: true,
              payment_due_days: 30,
            },
          ]),
      },
      { role: 'OWNER' },
    );
    // Today: the failing check, who is on, the people to chase - and nothing crowded
    expect(await screen.findByText(/Shift 1: payment modes add up/)).toBeInTheDocument();
    expect(await screen.findByText('Morning open')).toBeInTheDocument();
    expect(await screen.findByText(/Promised to pay today/)).toBeInTheDocument(); // the promised-date reminder
    expect(screen.queryByText('17 of 18 checks passed')).toBeNull();
    // More: the summaries
    await userEvent.click(screen.getByRole('link', { name: /^More:/ }));
    expect(await screen.findByText('17 of 18 checks passed')).toBeInTheDocument();
    expect(await screen.findByText('Morning shift open')).toBeInTheDocument();
    expect(await screen.findByText('₹0.30')).toBeInTheDocument(); // exact sum, no 0.30000000000000004
    expect(screen.getByText('2 credit customers, 1 overdue')).toBeInTheDocument();
  });

  it('shows the cashier only the shift entry list, in order, in the staff words', async () => {
    await openAs(
      ['shift.manage', 'sale.manage', 'expense.manage', 'reconciliation.manage'],
      '/today',
      figures,
      {},
      { role: 'DATA_ENTRY' },
    );
    const steps = within(await screen.findByRole('region', { name: /Shift entry/ })).getAllByRole(
      'listitem',
    );
    expect(
      steps.map(
        (li) => /\d(.*?)(Bill|Closing readings|Tea|Cash handed)/.exec(li.textContent ?? '')?.[1],
      ),
    ).toEqual([
      'Credit bills',
      'Close shift',
      'Expenses',
      'Advance, Final and bank deposits',
    ]);
    expect(screen.getByText(/Card \/ DTP Card \/ Phone Pay \/ PTM totals/)).toBeInTheDocument();
    expect(screen.getByText(/Advance, Final and bank deposits/)).toBeInTheDocument();
    expect(screen.queryByText('Sales Trend')).not.toBeInTheDocument();
    expect(screen.queryByText('Checks today')).not.toBeInTheDocument();
  });

  it('hides masters from the cashier menu but keeps the screens they work in', async () => {
    await openAs(
      [
        'shift.view',
        'shift.manage',
        'sale.view',
        'sale.manage',
        'employee.view',
        'fuel_price.view',
        'nozzle.view',
        'credit.view',
        'expense.view',
        'reconciliation.view',
      ],
      '/menu/operations',
      'Operations',
      {},
      { role: 'DATA_ENTRY' },
    );
    const list = within(await screen.findByRole('list', { name: 'Operations sections' }));
    expect(list.getAllByRole('link').map((l) => l.querySelector('.text-lg')?.textContent)).toEqual([
      'Bills',
      'Expenses',
      'Close Shift',
      'Credit Customers',
    ]);
    const nav = screen.getByRole('navigation', { name: 'Main' });
    expect(nav).not.toHaveTextContent('Masters');
    expect(nav).not.toHaveTextContent('Settings');
    expect(within(nav).getByRole('link', { name: 'Home' })).toBeInTheDocument();
  });
});
