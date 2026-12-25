create table if not exists public.authorized_editors (
  email text primary key,
  created_at timestamptz not null default now()
);

create table if not exists public.sites (
  codigo text primary key,
  data jsonb not null,
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id)
);

alter table public.authorized_editors enable row level security;
alter table public.sites enable row level security;

create policy "authorized editors read own email"
on public.authorized_editors for select to authenticated
using (email = lower(auth.jwt()->>'email'));

create policy "authorized editors read site edits"
on public.sites for select to authenticated
using (exists (
  select 1 from public.authorized_editors
  where email = lower(auth.jwt()->>'email')
));

create policy "authorized editors insert site edits"
on public.sites for insert to authenticated
with check (
  exists (
    select 1 from public.authorized_editors
    where email = lower(auth.jwt()->>'email')
  )
  and updated_by = auth.uid()
);

create policy "authorized editors update site edits"
on public.sites for update to authenticated
using (exists (
  select 1 from public.authorized_editors
  where email = lower(auth.jwt()->>'email')
))
with check (
  exists (
    select 1 from public.authorized_editors
    where email = lower(auth.jwt()->>'email')
  )
  and updated_by = auth.uid()
);

create policy "authorized editors delete site edits"
on public.sites for delete to authenticated
using (exists (
  select 1 from public.authorized_editors
  where email = lower(auth.jwt()->>'email')
));

insert into public.authorized_editors(email)
values ('geilerelias@gmail.com')
on conflict (email) do nothing;
