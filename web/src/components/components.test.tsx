import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { ColumnDef } from '@tanstack/react-table';
import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/errors';
import { DataTable } from './DataTable';
import { ErrorBoundary } from './ErrorBoundary';
import { locate, visibleCards } from './nav';
import { Button } from './ui/Button';
import { Dialog } from './ui/Dialog';
import { SelectField, TextField } from './ui/Field';
import { EmptyState, ErrorState, LoadingBlock } from './ui/States';
import { StatusBadge } from './ui/StatusBadge';
import { ToastProvider, useToast } from './ui/Toast';

interface Row {
  code: string;
  stock: string;
}
const columns: ColumnDef<Row>[] = [
  { accessorKey: 'code', header: 'Code' },
  { accessorKey: 'stock', header: 'Stock', meta: { numeric: true } },
];

describe('DataTable', () => {
  const data: Row[] = [
    { code: 'T2', stock: '20.000' },
    { code: 'T1', stock: '10.000' },
  ];

  it('is a real table with a caption, column headers and right-aligned numbers', () => {
    render(<DataTable caption="All tanks" columns={columns} data={data} empty={null} />);
    expect(screen.getByRole('table', { name: 'All tanks' })).toBeInTheDocument();
    expect(screen.getAllByRole('columnheader').map((h) => h.textContent)).toEqual([
      'Code',
      'Stock',
    ]);
    expect(screen.getByText('20.000').className).toContain('text-right');
  });

  it('sorts when a header is activated and reports aria-sort', async () => {
    render(<DataTable caption="All tanks" columns={columns} data={data} empty={null} />);
    await userEvent.click(screen.getByRole('button', { name: /code/i }));
    const body = screen.getAllByRole('row').slice(1);
    expect(within(body[0]!).getByText('T1')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: /code/i })).toHaveAttribute(
      'aria-sort',
      'ascending',
    );
  });

  it('shows the empty state instead of an empty table', () => {
    render(
      <DataTable
        caption="x"
        columns={columns}
        data={[]}
        empty={<EmptyState title="Nothing here" />}
      />,
    );
    expect(screen.queryByRole('table')).toBeNull();
    expect(screen.getByText('Nothing here')).toBeInTheDocument();
  });
});

describe('form primitives', () => {
  it('ties label, hint and error to the control for screen readers', () => {
    render(<TextField label="Quantity" hint="In litres" error="Enter a number." />);
    const input = screen.getByLabelText('Quantity');
    expect(input).toHaveAttribute('aria-invalid', 'true');
    const described = input.getAttribute('aria-describedby') ?? '';
    expect(document.getElementById(described)?.textContent).toContain('Enter a number.');
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a number.');
  });

  it('shows the hint when there is no error, and marks optional fields', () => {
    render(<TextField label="Reference" optional hint="Invoice number" />);
    expect(screen.getByText('Invoice number')).toBeInTheDocument();
    expect(screen.getByText('(optional)')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('renders a labelled select', () => {
    render(
      <SelectField label="Fuel type">
        <option>Petrol</option>
      </SelectField>,
    );
    expect(screen.getByRole('combobox', { name: 'Fuel type' })).toBeInTheDocument();
  });

  it('buttons are touch-sized and a loading button is disabled and busy', () => {
    render(<Button loading>Save</Button>);
    const button = screen.getByRole('button', { name: 'Save' });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute('aria-busy', 'true');
    expect(button.className).toContain('min-h-[44px]');
  });
});

describe('StatusBadge', () => {
  it('never relies on colour alone: it always has text and an icon', () => {
    const { container } = render(<StatusBadge tone="warn">Low - 18.0%</StatusBadge>);
    expect(screen.getByText('Low - 18.0%')).toBeInTheDocument();
    expect(container.querySelector('svg')).not.toBeNull();
  });
});

describe('Dialog', () => {
  function Harness() {
    const [open, setOpen] = useState(true);
    return (
      <>
        <button onClick={() => setOpen(true)}>Open</button>
        <Dialog open={open} onOpenChange={setOpen} title="Add tank">
          <input aria-label="Code" />
        </Dialog>
      </>
    );
  }

  it('is a labelled modal that Esc closes', async () => {
    render(<Harness />);
    expect(screen.getByRole('dialog', { name: 'Add tank' })).toBeInTheDocument();
    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('has a Close button with an accessible name', async () => {
    render(<Harness />);
    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).toBeNull();
  });
});

describe('Toast', () => {
  function Fire() {
    const toast = useToast();
    return (
      <>
        <button onClick={() => toast.success('Saved')}>ok</button>
        <button onClick={() => toast.error('Failed')}>bad</button>
      </>
    );
  }

  it('announces success politely and errors assertively; errors can be dismissed', async () => {
    render(
      <ToastProvider>
        <Fire />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByText('ok'));
    expect(screen.getByRole('status')).toHaveTextContent('Saved');
    await userEvent.click(screen.getByText('bad'));
    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('Failed');
    await userEvent.click(within(alert).getByRole('button', { name: 'Dismiss' }));
    expect(screen.queryByRole('alert')).toBeNull();
  });
});

describe('ErrorBoundary', () => {
  it('shows a recoverable message instead of a blank screen', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    let explode = true;
    function Bomb() {
      if (explode) throw new Error('kaboom');
      return <p>recovered</p>;
    }
    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent(/something went wrong/i);
    explode = false;
    await userEvent.click(screen.getByRole('button', { name: /reload this screen/i }));
    expect(screen.getByText('recovered')).toBeInTheDocument();
  });
});

describe('states', () => {
  it('loading is announced and has hidden text', () => {
    render(<LoadingBlock label="Loading tanks" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading tanks');
  });

  it('error state offers Try again for ordinary errors', async () => {
    const retry = vi.fn();
    render(
      <ErrorState error={new ApiError(500, 'internal_error', 'Server broke')} onRetry={retry} />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Server broke');
    await userEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect(retry).toHaveBeenCalled();
  });

  it('permission errors explain instead of offering a pointless retry', () => {
    render(<ErrorState error={new ApiError(403, 'permission_denied', 'x')} onRetry={vi.fn()} />);
    expect(screen.getByText(/do not have access/i)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /try again/i })).toBeNull();
  });
});

describe('permission-aware navigation', () => {
  const only =
    (...granted: string[]) =>
    (p: string) =>
      granted.includes(p);

  it('hides what the role cannot use, drops empty cards, and names a one-screen section after that screen', () => {
    const cards = visibleCards(only('inventory.view'));
    expect(cards.map((c) => c.label)).toEqual(['Masters', 'Reports']); // inventory.view also opens Reports
    expect(cards[0]?.hint).toBe('How much fuel is left'); // never promises staff or suppliers
    expect(cards[0]?.sections.map((s) => [s.label, s.hint])).toEqual([['Tanks', 'How much fuel is left']]);
  });

  it('shows nothing for a role with no permissions', () => {
    expect(visibleCards(only())).toEqual([]);
  });

  it('an owner gets four cards and sixteen sections, and no screen is listed twice', () => {
    const cards = visibleCards(() => true, 'OWNER');
    expect(cards.map((c) => c.label)).toEqual(['Operations', 'Masters', 'Reports', 'Settings']);
    const sections = cards.flatMap((c) => c.sections);
    expect(sections).toHaveLength(16);
    const to = sections.flatMap((s) => s.screens.map((x) => x.to));
    expect(new Set(to).size).toBe(to.length);
  });

  it('finds the section an address belongs to, closest match first', () => {
    const cards = visibleCards(() => true, 'OWNER');
    const at = (path: string) => {
      const found = locate(cards, path);
      return found && [found.card.label, found.section.label, found.screen.label];
    };
    expect(at('/tanks/t1')).toEqual(['Masters', 'Fuel, Tanks & Nozzles', 'Tanks']);
    expect(at('/credit/ageing')).toEqual(['Operations', 'Credit & Bank', 'Overdue Bills']);
    expect(at('/credit/customers/c1')).toEqual(['Operations', 'Credit & Bank', 'Credit Customers']);
    expect(at('/')).toBeNull();
    expect(at('/support')).toBeNull();
  });
});
