// Helper utility for provenance badges, colors and icons
export function getProvenanceStyle(label) {
  const l = (label || '').toLowerCase().trim()
  if (l.includes('facebook') || l.includes('fb')) {
    return {
      bg: 'var(--prov-fb-bg)',
      text: 'var(--prov-fb-text)',
      border: 'var(--prov-fb-border)',
      dot: 'var(--prov-fb-dot)',
      emoji: '📘'
    }
  }
  if (l.includes('whatsapp') || l.includes('wa')) {
    return {
      bg: 'var(--prov-wa-bg)',
      text: 'var(--prov-wa-text)',
      border: 'var(--prov-wa-border)',
      dot: 'var(--prov-wa-dot)',
      emoji: '💬'
    }
  }
  if (l.includes('tiktok')) {
    return {
      bg: 'var(--prov-tiktok-bg)',
      text: 'var(--prov-tiktok-text)',
      border: 'var(--prov-tiktok-border)',
      dot: 'var(--prov-tiktok-dot)',
      emoji: '🎵'
    }
  }
  if (l.includes('insta')) {
    return {
      bg: 'var(--prov-insta-bg)',
      text: 'var(--prov-insta-text)',
      border: 'var(--prov-insta-border)',
      dot: 'var(--prov-insta-dot)',
      emoji: '📸'
    }
  }
  if (l.includes('linkedin')) {
    return {
      bg: 'var(--prov-linkedin-bg)',
      text: 'var(--prov-linkedin-text)',
      border: 'var(--prov-linkedin-border)',
      dot: 'var(--prov-linkedin-dot)',
      emoji: '💼'
    }
  }
  if (l.includes('site') || l.includes('web') || l.includes('google')) {
    return {
      bg: 'var(--prov-web-bg)',
      text: 'var(--prov-web-text)',
      border: 'var(--prov-web-border)',
      dot: 'var(--prov-web-dot)',
      emoji: '🌐'
    }
  }
  if (l.includes('bouche') || l.includes('recommandation') || l.includes('ami')) {
    return {
      bg: 'var(--prov-ref-bg)',
      text: 'var(--prov-ref-text)',
      border: 'var(--prov-ref-border)',
      dot: 'var(--prov-ref-dot)',
      emoji: '🤝'
    }
  }
  if (l.includes('appel') || l.includes('phone') || l.includes('tel')) {
    return {
      bg: 'var(--prov-phone-bg)',
      text: 'var(--prov-phone-text)',
      border: 'var(--prov-phone-border)',
      dot: 'var(--prov-phone-dot)',
      emoji: '📞'
    }
  }
  if (l.includes('direct') || l.includes('boutique') || l.includes('magasin')) {
    return {
      bg: 'var(--prov-direct-bg)',
      text: 'var(--prov-direct-text)',
      border: 'var(--prov-direct-border)',
      dot: 'var(--prov-direct-dot)',
      emoji: '🏬'
    }
  }
  return {
    bg: 'var(--prov-default-bg)',
    text: 'var(--prov-default-text)',
    border: 'var(--prov-default-border)',
    dot: 'var(--prov-default-dot)',
    emoji: '🏷️'
  }
}
