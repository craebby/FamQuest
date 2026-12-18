import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router'

import { useMe, useSetupStatus } from './api/auth'
import { ApiError } from './api/client'
import { AppShell } from './components/AppShell'
import { EveningFilter } from './components/EveningFilter'
import { Button, FullScreenMessage } from './components/ui'
import { errorMessage } from './errors'
import { useReloadOnNewVersion } from './newVersion'
import { applyFamilyLanguage } from './i18n'
import { CalendarPage } from './pages/CalendarPage'
import { ChoresPage } from './pages/ChoresPage'
import { FamilyPage } from './pages/FamilyPage'
import { FramePage } from './pages/FramePage'
import { KITCHEN_PATH, KitchenPage } from './pages/KitchenPage'
import { LoginPage } from './pages/LoginPage'
import { MealsPage } from './pages/MealsPage'
import { MealiePage } from './pages/MealiePage'
import { AppsPage } from './pages/AppsPage'
import { RecipesPage } from './pages/RecipesPage'
import { ShopPage } from './pages/ShopPage'
import { ShoppingPage } from './pages/ShoppingPage'
import { ParentsPage } from './pages/ParentsPage'
import { PersonPage } from './pages/PersonPage'
import { RewardsPage } from './pages/RewardsPage'
import { CompanionPage } from './pages/CompanionPage'
import { TimetablePage } from './pages/TimetablePage'
import { SetupPage } from './pages/SetupPage'
import { TasksWeekPage } from './pages/TasksWeekPage'
import { TodayPage } from './pages/TodayPage'
import { SHOP_PATH } from './pwa'

/** Seiten ohne Navigationsleiste, zu denen es nach dem Anmelden zurückgeht. */
const RETURN_PATHS = [KITCHEN_PATH, SHOP_PATH]

function Loading() {
  const { t } = useTranslation()
  return (
    <FullScreenMessage>
      <p role="status">{t('common.loading')}</p>
    </FullScreenMessage>
  )
}

function LoadError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const { t } = useTranslation()
  return (
    <FullScreenMessage>
      <p role="alert">{errorMessage(t, error)}</p>
      <Button onClick={onRetry}>{t('actions.retry')}</Button>
    </FullScreenMessage>
  )
}

/** Vor dem ersten Setup führt jeder Weg zur Setup-Seite, danach nie wieder. */
function SetupGate() {
  const status = useSetupStatus()
  const { pathname } = useLocation()

  if (status.isPending) return <Loading />
  // Ohne Netz (Einkaufs-App im Laden) reicht der auf dem Gerät gespeicherte Stand.
  if (!status.data) return <LoadError error={status.error} onRetry={() => void status.refetch()} />

  const required = status.data.setup_required
  if (required && pathname !== '/setup') return <Navigate to="/setup" replace />
  if (!required && pathname === '/setup') return <Navigate to="/" replace />
  return <Outlet />
}

/** Seiten, die eine Anmeldung brauchen. Setzt außerdem die Sprache der Familie. */
function RequireAuth() {
  const me = useMe()
  const { pathname } = useLocation()
  const familyLanguage = me.data?.family.default_language

  useEffect(() => {
    if (familyLanguage) applyFamilyLanguage(familyLanguage)
  }, [familyLanguage])

  if (me.isPending) return <Loading />
  if (me.isError) {
    if (me.error instanceof ApiError && me.error.status === 401)
      // Küchenansicht und Einkaufs-App merken sich ihre Adresse: Nach dem Anmelden geht es
      // dorthin zurück.
      return (
        <Navigate
          to="/login"
          replace
          state={RETURN_PATHS.includes(pathname) ? { from: pathname } : null}
        />
      )
    // Ohne Netz (Einkaufs-App im Laden) reicht die auf dem Gerät gespeicherte Anmeldung.
    if (!me.data) return <LoadError error={me.error} onRetry={() => void me.refetch()} />
  }
  return (
    <>
      <Outlet />
      <EveningFilter />
    </>
  )
}

function LoginRoute() {
  const me = useMe()
  const from = (useLocation().state as { from?: string } | null)?.from
  if (me.isPending) return <Loading />
  return me.isSuccess ? (
    <Navigate to={from && RETURN_PATHS.includes(from) ? from : '/'} replace />
  ) : (
    <LoginPage />
  )
}

export default function App() {
  // Die Einkaufs-App bekommt neue Versionen über ihren Service Worker.
  useReloadOnNewVersion(useLocation().pathname !== SHOP_PATH)
  return (
    <Routes>
      <Route element={<SetupGate />}>
        <Route path="/setup" element={<SetupPage />} />
        <Route path="/login" element={<LoginRoute />} />
        <Route element={<RequireAuth />}>
          <Route element={<AppShell />}>
            <Route index element={<TodayPage />} />
            <Route path="/tasks" element={<FamilyPage />} />
            <Route path="/tasks/week" element={<TasksWeekPage />} />
            <Route path="/member/:memberId" element={<PersonPage />} />
            <Route path="/companion" element={<CompanionPage />} />
            <Route path="/companion/:memberId" element={<CompanionPage />} />
            <Route path="/timetable" element={<TimetablePage />} />
            <Route path="/timetable/:memberId" element={<TimetablePage />} />
            <Route path="/rewards" element={<RewardsPage />} />
            <Route path="/rewards/:memberId" element={<RewardsPage />} />
            <Route path="/calendar" element={<CalendarPage />} />
            <Route path="/meals" element={<MealsPage />} />
            <Route path="/meals/recipes" element={<RecipesPage />} />
            <Route path="/mealie" element={<MealiePage />} />
            <Route path="/apps/:number?" element={<AppsPage />} />
            <Route path="/shopping" element={<ShoppingPage installable />} />
            <Route path="/household" element={<ChoresPage />} />
          </Route>
          <Route path="/frame" element={<FramePage />} />
          <Route path={KITCHEN_PATH} element={<KitchenPage />} />
          <Route path={SHOP_PATH} element={<ShopPage />} />
          <Route path="/parents/:area?" element={<ParentsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
