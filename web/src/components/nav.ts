// The menu: four cards on the home page, each opening a short list of sections. A section gathers the screens that belong together;
// they show as tabs across its top. Order matters: Operations follows the working day. Every screen keeps its own permission, so a
// person only ever sees what their role allows, and a section or card with nothing in it disappears.
export interface NavScreen {
  label: string;
  to: string;
  /** One permission, or a list where holding ANY of them is enough (the Reports entry). */
  permission: string | string[];
  /** Roles that hold the permission (for dropdowns) but should not see this in their short menu. */
  hideFor?: string[];
  /** Other addresses that belong to this screen. */
  also?: string[];
  /** Said instead of the section's own line when this is the only screen of it the person may open. */
  hint?: string;
  /** Extra words the search box should find it by. */
  keywords?: string;
}
export interface NavSection {
  label: string;
  hint: string;
  screens: NavScreen[];
}
export interface NavCard {
  id: 'masters' | 'operations' | 'reports' | 'settings';
  label: string;
  hint: string;
  sections: NavSection[];
}

export const NAV_CARDS: NavCard[] = [
  {
    id: 'operations',
    label: 'Operations',
    hint: 'The day’s work, in the order you do it',
    sections: [
      {
        label: 'Attendance',
        hint: 'Who came today, and who is on leave',
        screens: [
          { label: 'Attendance', permission: 'attendance.view', to: '/attendance' },
          { label: 'Leave', permission: 'leave.view', to: '/leave' },
        ],
      },
      {
        label: 'Bills',
        hint: 'Write credit and DTP card bills, and look up old ones',
        screens: [
          { label: 'New Bill', permission: 'sale.manage', to: '/terminal', keywords: 'terminal' },
          { label: 'All Bills', permission: 'sale.view', to: '/sales', keywords: 'sales', hint: 'Look up old bills' },
        ],
      },
      {
        label: 'Expenses',
        hint: 'Tea, trips, repairs and other money spent',
        screens: [{ label: 'Expenses', permission: 'expense.view', to: '/expenses' }],
      },
      {
        label: 'Oil & Bowser Van',
        hint: 'Oil sold, and diesel delivered by the van',
        screens: [
          { label: 'Oil', permission: 'lubricant.view', to: '/lubricants', keywords: 'lubricants', hint: 'Oil stock and oil sold' },
          { label: 'Bowser Van', permission: 'bowser.view', to: '/bowser', keywords: 'bouser', hint: 'Diesel delivered by the van' },
        ],
      },
      {
        label: 'Close Shift',
        hint: 'Type the readings, count the money, see if it matches',
        screens: [
          { label: 'Close Shift', permission: 'shift.manage', to: '/close-shift', also: ['/shift-close'] },
          {
            label: 'Card & Phone Pay',
            permission: 'reconciliation.manage',
            to: '/shift-totals',
            hideFor: ['DATA_ENTRY'],
            keywords: 'totals ptm dtp',
            hint: 'Card, DTP Card, Phone Pay and PTM totals',
          },
          {
            label: 'Cash & Deposits',
            permission: 'reconciliation.view',
            to: '/reconciliation',
            keywords: 'reconciliation advance final bank',
            hint: 'Cash handed over and put in the bank',
          },
          { label: 'All Shifts', permission: 'shift.view', to: '/shifts', hint: 'Open a shift, or look at an old one' },
          { label: 'My Shift', permission: 'my_assignment.view', to: '/my-shift', hint: 'The nozzle you are on now' },
        ],
      },
      {
        label: 'Check & Approve',
        hint: 'See what does not match, then approve the day',
        screens: [
          { label: 'Approve', permission: 'entry.view', to: '/review', hideFor: ['DATA_ENTRY'], keywords: 'review lock verify' },
          { label: 'Checks', permission: 'check.view', to: '/checks', hint: 'See what does not match' },
          { label: 'Day Summary', permission: 'digest.view', to: '/digest', keywords: 'daily digest' },
        ],
      },
      {
        label: 'Credit & Bank',
        hint: 'Who owes money, and what has reached the bank',
        screens: [
          { label: 'Credit Customers', permission: 'credit.view', to: '/credit', hint: 'Who owes money, and payments received' },
          {
            label: 'Overdue Bills',
            permission: 'credit.view',
            to: '/credit/ageing',
            hideFor: ['DATA_ENTRY'],
            keywords: 'credit ageing',
          },
          { label: 'Bank Matching', permission: 'bank_recon.view', to: '/bank', hint: 'Match the bank statement with the books' },
        ],
      },
    ],
  },
  {
    id: 'masters',
    label: 'Masters',
    hint: 'Staff, fuel prices, tanks and suppliers',
    sections: [
      {
        label: 'Staff & Salary',
        hint: 'Everyone who works here, and what they are paid',
        screens: [
          { label: 'Employees', permission: 'employee.view', to: '/employees', hideFor: ['DATA_ENTRY'], hint: 'Everyone who works here' },
          { label: 'Payroll', permission: 'payroll.view', to: '/payroll', keywords: 'salary', hint: 'Prepare and pay salaries' },
        ],
      },
      {
        label: 'Fuel, Tanks & Nozzles',
        hint: 'Today’s prices, fuel left in the tanks, and the machines',
        screens: [
          {
            label: 'Fuel Prices',
            permission: 'fuel_price.view',
            to: '/fuel-prices',
            hideFor: ['DATA_ENTRY'],
            hint: 'Today’s price of each fuel',
          },
          { label: 'Tanks', permission: 'inventory.view', to: '/tanks', hint: 'How much fuel is left' },
          {
            label: 'Nozzles & Dispensers',
            permission: 'nozzle.view',
            to: '/nozzles',
            hideFor: ['DATA_ENTRY'],
            hint: 'The machines and their nozzles',
          },
        ],
      },
      {
        label: 'Suppliers & Purchases',
        hint: 'Order fuel, receive tankers and pay suppliers',
        // One screen: its own tabs are suppliers, purchase orders and invoices.
        screens: [
          {
            label: 'Suppliers & Purchases',
            permission: 'procurement.view',
            to: '/procurement',
            keywords: 'procurement orders invoices tanker delivery',
          },
        ],
      },
    ],
  },
  {
    id: 'reports',
    label: 'Reports',
    hint: 'How the pump is doing, to read or print',
    sections: [
      {
        label: 'Today’s Figures',
        hint: 'Sales, tank levels and who is on shift right now',
        screens: [
          {
            label: 'Today’s Figures',
            permission: ['sale.view', 'shift.view', 'inventory.view', 'credit.view'],
            to: '/today',
            hideFor: ['DATA_ENTRY'],
            also: ['/more'],
            keywords: 'dashboard more',
          },
        ],
      },
      {
        label: 'Daily Report',
        hint: 'The two-sided report for one day',
        screens: [{ label: 'Daily Report', permission: 'daily_report.view', to: '/daily-report' }],
      },
      {
        label: 'All Reports',
        hint: 'Sales, expenses, credit, stock and more',
        screens: [
          {
            label: 'All Reports',
            permission: [
              'inventory.view',
              'sale.view',
              'expense.view',
              'credit.view',
              'reconciliation.view',
              'analytics.view',
            ],
            to: '/reports',
            hideFor: ['DATA_ENTRY'],
            also: ['/analytics'],
          },
        ],
      },
    ],
  },
  {
    id: 'settings',
    label: 'Settings',
    hint: 'Pump details, logins and backups',
    sections: [
      {
        label: 'Pump Setup',
        hint: 'The pump’s name and address, and the owners’ rules',
        screens: [
          {
            label: 'Company Profile',
            permission: 'settings.view',
            to: '/settings',
            hideFor: ['DATA_ENTRY'],
            hint: 'The pump’s name and address',
          },
          { label: 'Owner Choices', permission: 'owner_choice.manage', to: '/owner-choices', keywords: 'rules' },
        ],
      },
      {
        label: 'Users & Devices',
        hint: 'Who can sign in, and from which computers',
        screens: [
          { label: 'Users', permission: 'user.manage', to: '/users', hint: 'Who can sign in' },
          { label: 'Devices', permission: 'device.manage', to: '/devices' },
        ],
      },
      {
        label: 'Backup & Health',
        hint: 'Keep the data safe, and see who changed what',
        screens: [
          { label: 'Backups', permission: 'backup.manage', to: '/backups', hint: 'Save a copy of the data' },
          { label: 'System Health', permission: 'system_health.view', to: '/system-health' },
          { label: 'Email Summary', permission: 'mail.manage', to: '/mail' },
          { label: 'Audit Log', permission: 'audit.view', to: '/audit', hint: 'Who changed what, and when' },
        ],
      },
    ],
  },
];

/** The cards with only what this user may open. A section left with one screen takes that screen's name, so it never promises more. */
export function visibleCards(can: (permission: string) => boolean, role?: string | null): NavCard[] {
  const allowed = (s: NavScreen) =>
    (Array.isArray(s.permission) ? s.permission.some(can) : can(s.permission)) && !(role && s.hideFor?.includes(role));
  return NAV_CARDS.map((card) => ({
    ...card,
    sections: card.sections
      .map((section) => {
        const screens = section.screens.filter(allowed);
        const only = screens.length === 1 && section.screens.length > 1 ? screens[0]! : null;
        return only
          ? { label: only.label, hint: only.hint ?? section.hint, screens }
          : { ...section, screens };
      })
      .filter((section) => section.screens.length > 0),
  }))
    .filter((card) => card.sections.length > 0)
    .map((card) => (card.sections.length === 1 ? { ...card, hint: card.sections[0]!.hint } : card));
}

const covers = (base: string, path: string) => path === base || path.startsWith(`${base}/`);

/** Which card, section and screen an address belongs to (the closest match: /credit/ageing is Overdue Bills, /credit/customers/1 is Credit). */
export function locate(cards: NavCard[], path: string): { card: NavCard; section: NavSection; screen: NavScreen } | null {
  let best: { card: NavCard; section: NavSection; screen: NavScreen } | null = null;
  let length = 0;
  for (const card of cards)
    for (const section of card.sections)
      for (const screen of section.screens)
        for (const base of [screen.to, ...(screen.also ?? [])])
          if (base.length > length && covers(base, path)) {
            best = { card, section, screen };
            length = base.length;
          }
  return best;
}

export const cardPath = (id: NavCard['id']) => `/menu/${id}`;
