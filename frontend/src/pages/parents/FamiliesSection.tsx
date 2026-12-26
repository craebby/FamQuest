import { type FormEvent, useState } from 'react'
import { useTranslation } from 'react-i18next'
import HouseIcon from '~icons/fluent-emoji-flat/house-with-garden'
import EnvelopeIcon from '~icons/fluent-emoji-flat/envelope-with-arrow'
import LockIcon from '~icons/fluent-emoji-flat/locked'
import UnlockIcon from '~icons/fluent-emoji-flat/unlocked'
import TrashIcon from '~icons/fluent-emoji-flat/wastebasket'
import CopyIcon from '~icons/lucide/copy'

import {
  type FamilyInvite,
  type ManagedFamily,
  inviteUrl,
  useCreateFamily,
  useDeleteFamily,
  useFamilies,
  useRenewInvite,
  useSuspendFamily,
} from '../../api/families'
import { Alert, Button, Section, TextField } from '../../components/ui'
import { errorMessage } from '../../errors'

/**
 * Mehrere Familien auf einer Installation: nur für den Betreiber (Admin der ersten Familie).
 * Neue Familien bekommen einen Einladungslink und richten sich damit selbst ein.
 */
export function FamiliesSection() {
  const { t, i18n } = useTranslation()
  const families = useFamilies(true)
  const create = useCreateFamily()
  const renew = useRenewInvite()
  const suspend = useSuspendFamily()
  const remove = useDeleteFamily()
  const [deleting, setDeleting] = useState<number | null>(null)
  const [typed, setTyped] = useState('')
  const [notice, setNotice] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [invite, setInvite] = useState<FamilyInvite | null>(null)
  const [confirm, setConfirm] = useState<number | null>(null)
  const language = i18n.resolvedLanguage ?? i18n.language
  const date = new Intl.DateTimeFormat(language, { dateStyle: 'medium' })
  const error = create.error ?? renew.error ?? suspend.error ?? remove.error ?? families.error

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) return
    create.mutate(name.trim(), {
      onSuccess: (created) => {
        setInvite(created)
        setName('')
      },
    })
  }

  const status = (family: ManagedFamily) => {
    if (family.suspended) return t('families.status_suspended')
    if (family.accounts > 0) return t('families.status_active', { count: family.accounts })
    if (family.invite_expires_at) {
      return t('families.status_invited', {
        date: date.format(new Date(family.invite_expires_at)),
      })
    }
    return t('families.status_expired')
  }

  return (
    <Section title={t('families.section')}>
      <p className="-mt-2 text-base text-slate-500">{t('families.hint')}</p>
      {error ? <Alert>{errorMessage(t, error)}</Alert> : null}
      {notice && (
        <p role="status" className="text-lg font-semibold text-emerald-700">
          {notice}
        </p>
      )}
      {invite && <InviteLink invite={invite} onDone={() => setInvite(null)} />}

      <ul className="flex flex-col gap-2">
        {families.data?.map((family) => (
          <li
            key={family.id}
            className={`flex flex-wrap items-center gap-3 rounded-2xl p-3 ring-2 ${
              family.suspended ? 'bg-red-50 ring-red-200' : 'bg-slate-50 ring-slate-200'
            }`}
          >
            {family.suspended ? (
              <LockIcon className="size-10 shrink-0" aria-hidden="true" />
            ) : (
              <HouseIcon className="size-10 shrink-0" aria-hidden="true" />
            )}
            <div className="flex min-w-0 flex-1 flex-col">
              <span className="truncate text-lg font-bold text-slate-800">
                {family.name}
                {family.first && (
                  <span className="ml-2 text-base font-normal text-slate-500">
                    {t('families.yours')}
                  </span>
                )}
              </span>
              <span className="text-base text-slate-500">{status(family)}</span>
            </div>
            {!family.first && (
              <div className="flex flex-wrap gap-2">
                {family.accounts === 0 && !family.suspended && (
                  <Button
                    variant="secondary"
                    disabled={renew.isPending}
                    onClick={() => renew.mutate(family.id, { onSuccess: setInvite })}
                  >
                    <EnvelopeIcon className="size-6" aria-hidden="true" />
                    {t('families.new_link')}
                  </Button>
                )}
                {family.suspended ? (
                  <Button
                    variant="secondary"
                    disabled={suspend.isPending}
                    onClick={() => suspend.mutate({ id: family.id, suspended: false })}
                  >
                    <UnlockIcon className="size-6" aria-hidden="true" />
                    {t('families.unsuspend')}
                  </Button>
                ) : confirm === family.id ? (
                  <>
                    <Button
                      variant="danger"
                      disabled={suspend.isPending}
                      onClick={() =>
                        suspend.mutate(
                          { id: family.id, suspended: true },
                          { onSettled: () => setConfirm(null) },
                        )
                      }
                    >
                      {t('families.suspend_confirm', { name: family.name })}
                    </Button>
                    <Button variant="secondary" onClick={() => setConfirm(null)}>
                      {t('actions.cancel')}
                    </Button>
                  </>
                ) : (
                  <Button variant="secondary" onClick={() => setConfirm(family.id)}>
                    <LockIcon className="size-6" aria-hidden="true" />
                    {t('families.suspend')}
                  </Button>
                )}
                {deleting !== family.id && (
                  <Button
                    variant="danger"
                    onClick={() => {
                      setDeleting(family.id)
                      setTyped('')
                      setNotice(null)
                    }}
                  >
                    <TrashIcon className="size-6" aria-hidden="true" />
                    {t('families.delete')}
                  </Button>
                )}
              </div>
            )}
            {deleting === family.id && (
              <form
                className="flex w-full flex-col gap-3 rounded-2xl bg-red-50 p-4"
                onSubmit={(event) => {
                  event.preventDefault()
                  remove.mutate(
                    { id: family.id, name: typed },
                    {
                      onSuccess: () => {
                        setDeleting(null)
                        setNotice(t('families.deleted', { name: family.name }))
                      },
                    },
                  )
                }}
              >
                <p className="text-lg font-semibold text-red-800">
                  {t('families.delete_warning', { name: family.name })}
                </p>
                <TextField
                  label={t('families.delete_name')}
                  value={typed}
                  placeholder={family.name}
                  autoComplete="off"
                  onChange={(event) => setTyped(event.target.value)}
                />
                <div className="flex flex-wrap gap-3">
                  <Button
                    type="submit"
                    variant="danger"
                    disabled={
                      remove.isPending ||
                      typed.trim().toLowerCase() !== family.name.trim().toLowerCase()
                    }
                  >
                    {t('families.delete_confirm')}
                  </Button>
                  <Button variant="secondary" onClick={() => setDeleting(null)}>
                    {t('actions.cancel')}
                  </Button>
                </div>
              </form>
            )}
          </li>
        ))}
      </ul>

      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <TextField
          label={t('families.name')}
          placeholder={t('families.name_placeholder')}
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={100}
          autoComplete="off"
        />
        <Button type="submit" className="self-start" disabled={create.isPending || !name.trim()}>
          <EnvelopeIcon className="size-7" aria-hidden="true" />
          {create.isPending ? t('families.creating') : t('families.create')}
        </Button>
      </form>
    </Section>
  )
}

/** Der Einladungslink, zum Kopieren und Weitergeben. */
function InviteLink({ invite, onDone }: { invite: FamilyInvite; onDone: () => void }) {
  const { t } = useTranslation()
  const [copied, setCopied] = useState(false)
  const url = inviteUrl(invite)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
    } catch {
      // Ohne Zwischenablage (z. B. ohne HTTPS) bleibt Markieren und Kopieren von Hand.
    }
  }
  return (
    <div
      role="status"
      className="flex flex-col gap-3 rounded-2xl bg-green-50 p-4 ring-2 ring-green-300"
    >
      <p className="text-lg font-bold text-green-900">
        {t('families.invite_ready', { name: invite.family.name })}
      </p>
      <code className="rounded-xl bg-white p-3 text-base break-all text-slate-800 select-all">
        {url}
      </code>
      <p className="text-base text-green-900">{t('families.invite_hint')}</p>
      <div className="flex flex-wrap gap-3">
        {window.isSecureContext && (
          <Button variant="secondary" onClick={() => void copy()}>
            <CopyIcon className="size-6" aria-hidden="true" />
            {copied ? t('integrations.copied') : t('integrations.copy')}
          </Button>
        )}
        <Button onClick={onDone}>{t('integrations.created_done')}</Button>
      </div>
    </div>
  )
}
