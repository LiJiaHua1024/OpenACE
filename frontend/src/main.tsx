import ReactDOM from 'react-dom/client'
import App from './App'
import { I18nProvider } from './i18n'
import './styles/tokens.css'
import './styles.css'
import './styles/primitives.css'
import './styles/transport.css'
import './styles/tracks-mixer-lanes.css'
import './styles/editors.css'
import './styles/inspector-modals.css'
import './styles/v2-studio.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <I18nProvider>
    <App />
  </I18nProvider>,
)
