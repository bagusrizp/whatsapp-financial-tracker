-- Target state for the multi-user WhatsApp finance tracker.
-- This file is the final shape, not a migration script.
-- Live changes run in order from supabase/migrations/.

create table users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    whatsapp_number TEXT NOT NULL UNIQUE
        CHECK (whatsapp_number ~ '^[1-9][0-9]{7,14}$'),
    display_name TEXT
        CHECK (display_name IS NULL OR char_length(display_name) BETWEEN 1 AND 60),
    role TEXT NOT NULL DEFAULT 'user'
        CHECK (role IN ('admin', 'user')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    disabled_at TIMESTAMPTZ,
    disabled_reason TEXT
        CHECK (disabled_reason IS NULL OR disabled_reason IN ('owner', 'billing')),
    CONSTRAINT users_disabled_pair
        CHECK ((disabled_at IS NULL) = (disabled_reason IS NULL))
);

create table transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type TEXT NOT NULL
        CHECK (type IN ('income', 'expense', 'savings_allocation', 'savings_withdrawal')),
    amount NUMERIC(12,2) NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    wamid TEXT UNIQUE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

create index idx_trans_user_type_cat_created
    on transactions (user_id, type, category, created_at);
create index idx_trans_user_type_created
    on transactions (user_id, type, created_at);

create table invites (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code_hash TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL CHECK (char_length(label) BETWEEN 1 AND 60),
    created_by UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ,
    used_by UUID REFERENCES users(id) ON DELETE RESTRICT,
    used_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    CHECK ((used_by IS NULL) = (used_at IS NULL))
);

create table sender_state (
    whatsapp_number TEXT PRIMARY KEY,
    join_failures INT NOT NULL DEFAULT 0,
    window_start TIMESTAMPTZ NOT NULL DEFAULT now(),
    blocked_until TIMESTAMPTZ,
    banner_sent_at TIMESTAMPTZ
);

create table pockets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    name TEXT NOT NULL CHECK (name ~ '^[a-z0-9_]{1,20}$'),
    aliases TEXT[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, name)
);

alter table users        enable row level security;
alter table transactions enable row level security;
alter table invites      enable row level security;
alter table sender_state enable row level security;
alter table pockets      enable row level security;

revoke all on table users, transactions, invites, sender_state, pockets
    from anon, authenticated;

grant all on table users, transactions, invites, sender_state, pockets
    to service_role;
