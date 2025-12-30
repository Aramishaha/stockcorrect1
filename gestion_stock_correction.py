"""
Système de Gestion Optimisée des Stocks Multi-Produits
Auteur: BUT 2 - R3.02 DEVEFF - PRJ 01
Date: 12/2025
Version: 3.0 FINALE (Fichier Unique)

Architecture: 2 MODES de Gestion des Ruptures/Alarmes
- MODE 1 : PRÉDICTIF (Loi de Poisson)
- MODE 2 : RÉACTIF (Backorder + Substitution)
"""

from collections import deque
from datetime import datetime
from typing import List, Dict, Optional
import math

# Import modèles probabilistes
try:
    from scipy.stats import poisson, triang
    SCIPY_DISPONIBLE = True
except ImportError:
    SCIPY_DISPONIBLE = False
    print("⚠️  scipy non installé")


# ============================================================================
# MODÈLES PROBABILISTES
# ============================================================================

class CalculSeuil:
    """
    Calcule seuil optimal via loi de Poisson
    VA: Seuil justifié mathématiquement
    """
    
    @staticmethod
    def seuil_optimal(lambda_demande: float, 
                     niveau_service: float = 0.95) -> int:
        """
        Calcule seuil pour niveau service donné
        VA: Garantit satisfaction client calculée
        """
        if not SCIPY_DISPONIBLE:
            return 3
        
        seuil = 0
        proba_cumul = 0
        
        while proba_cumul < niveau_service:
            proba_cumul += poisson.pmf(seuil, lambda_demande)
            seuil += 1
        
        return seuil
    
    @staticmethod
    def proba_rupture(stock_actuel: int, 
                     lambda_demande: float) -> float:
        """
        Calcule probabilité de rupture
        VA: Anticipe risques avec précision
        """
        if not SCIPY_DISPONIBLE:
            return 0.5
        
        proba_ok = poisson.cdf(stock_actuel, lambda_demande)
        return 1 - proba_ok


class EstimationDelai:
    """
    Estime délais via loi triangulaire
    VA: Prévisions réalistes avec incertitude
    """
    
    def __init__(self, min_jours: float, mode_jours: float, 
                 max_jours: float):
        """Initialise avec bornes optimiste/probable/pessimiste"""
        self.min = min_jours
        self.mode = mode_jours
        self.max = max_jours
        self._init_distribution()
    
    def _init_distribution(self) -> None:
        """Initialise distribution triangulaire"""
        if SCIPY_DISPONIBLE:
            parametre_forme = self._calculer_parametre_forme()
            self.dist = triang(
                parametre_forme, 
                loc=self.min, 
                scale=self.max - self.min
            )
        else:
            self.dist = None
    
    def _calculer_parametre_forme(self) -> float:
        """Calcule paramètre c pour scipy"""
        numerateur = self.mode - self.min
        denominateur = self.max - self.min
        return numerateur / denominateur
    
    def delai_moyen(self) -> float:
        """Délai moyen = (min + mode + max) / 3"""
        return (self.min + self.mode + self.max) / 3
    
    def delai_percentile(self, percentile: float) -> float:
        """Délai pour percentile donné"""
        if SCIPY_DISPONIBLE:
            return self.dist.ppf(percentile)
        else:
            return self.min + percentile * (self.max - self.min)


# ============================================================================
# MODE 1 : GESTION PRÉDICTIVE (LOI DE POISSON)
# ============================================================================

class ModePredictif:
    """
    MODE 1 : Gestion PRÉDICTIVE via Poisson
    VA: Anticipe ruptures AVANT qu'elles surviennent
    """
    
    def __init__(self, lambda_demande: float = 4.5, 
                 niveau_service: float = 0.95):
        """Initialise mode prédictif"""
        self.lambda_demande = lambda_demande
        self.niveau_service = niveau_service
        self.seuil_optimal = CalculSeuil.seuil_optimal(
            lambda_demande, 
            niveau_service
        )
        self._afficher_initialisation()
    
    def _afficher_initialisation(self) -> None:
        """Affiche paramètres initialisation"""
        print(f"📊 MODE 1 (PRÉDICTIF) initialisé:")
        print(f"   Seuil optimal: {self.seuil_optimal} unités")
        print(f"   λ demande: {self.lambda_demande}")
        print(f"   Niveau service: {self.niveau_service:.0%}")
    
    def analyser_stock(self, produit_id: str, 
                      quantite_actuelle: int) -> Dict:
        """
        Analyse prédictive complète
        VA: Décision éclairée par probabilités
        """
        p_rupture = self._calculer_proba_rupture(quantite_actuelle)
        besoin_alarme = self._evaluer_besoin_alarme(quantite_actuelle)
        niveau_urgence = self._categoriser_urgence(p_rupture)
        action = self._recommander_action(p_rupture)
        
        return self._construire_analyse(
            produit_id, quantite_actuelle, p_rupture,
            besoin_alarme, niveau_urgence, action
        )
    
    def _calculer_proba_rupture(self, quantite: int) -> float:
        """Calcule probabilité rupture"""
        return CalculSeuil.proba_rupture(
            quantite, 
            self.lambda_demande
        )
    
    def _evaluer_besoin_alarme(self, quantite: int) -> bool:
        """Évalue si alarme nécessaire"""
        return quantite < self.seuil_optimal
    
    def _categoriser_urgence(self, proba_rupture: float) -> str:
        """Catégorise niveau urgence"""
        if proba_rupture < 0.20:
            return "FAIBLE"
        elif proba_rupture < 0.50:
            return "MODÉRÉ"
        elif proba_rupture < 0.80:
            return "ÉLEVÉ"
        else:
            return "CRITIQUE"
    
    def _recommander_action(self, proba_rupture: float) -> str:
        """Recommande action selon probabilité"""
        if proba_rupture < 0.20:
            return "Surveillance normale"
        elif proba_rupture < 0.50:
            return "Prévoir réapprovisionnement"
        elif proba_rupture < 0.80:
            return "Réappro sous 48h"
        else:
            return "🚨 RÉAPPRO URGENT"
    
    def _construire_analyse(self, produit_id: str, quantite: int,
                           p_rupture: float, besoin_alarme: bool,
                           niveau_urgence: str, action: str) -> Dict:
        """Construit dictionnaire analyse"""
        return {
            'produit_id': produit_id,
            'quantite_actuelle': quantite,
            'seuil_optimal': self.seuil_optimal,
            'probabilite_rupture': p_rupture,
            'besoin_alarme': besoin_alarme,
            'niveau_urgence': niveau_urgence,
            'action_recommandee': action,
            'mode': 'PRÉDICTIF'
        }


# ============================================================================
# MODE 2 : GESTION RÉACTIVE (2 STRATÉGIES)
# ============================================================================

class StrategieBackorder:
    """
    Stratégie 2.1 : Backorder avec estimation
    VA: Transparence via loi Triangulaire
    """
    
    def __init__(self, min_delai: float, mode_delai: float,
                 max_delai: float):
        """Initialise avec modèle délai"""
        self.commandes_attente = []
        self.modele_delai = EstimationDelai(
            min_delai, mode_delai, max_delai
        )
        self.min_delai = min_delai
        self.max_delai = max_delai
    
    def traiter(self, produit_id: str) -> str:
        """
        Enregistre backorder avec estimation
        VA: Prévision probabiliste délai
        """
        delai_moyen = self.modele_delai.delai_moyen()
        delai_90 = self.modele_delai.delai_percentile(0.90)
        
        self._enregistrer_commande(produit_id, delai_moyen, delai_90)
        
        return self._formater_message(
            produit_id, delai_moyen, delai_90
        )
    
    def _enregistrer_commande(self, produit_id: str, 
                             delai_moyen: float, delai_90: float) -> None:
        """Enregistre commande en attente"""
        commande = {
            'produit_id': produit_id,
            'date_commande': datetime.now(),
            'delai_moyen': delai_moyen,
            'delai_90%': delai_90
        }
        self.commandes_attente.append(commande)
    
    def _formater_message(self, produit_id: str, 
                         delai_moyen: float, delai_90: float) -> str:
        """Formate message backorder"""
        lignes = [
            f"\n📋 BACKORDER créé pour {produit_id}",
            f"   Délai moyen:     {delai_moyen:.1f} jours",
            f"   Confiance 90%:   avant {delai_90:.1f} jours",
            f"   Pire scénario:   {self.max_delai} jours",
            f"   En attente:      {len(self.commandes_attente)}"
        ]
        return "\n".join(lignes)


class StrategieSubstitution:
    """
    Stratégie 2.2 : Substitution alternative
    VA: Solution immédiate via stock
    """
    
    def traiter(self, produit_id: str, stock) -> str:
        """
        Cherche et propose alternatives
        VA: Optimise utilisation stock
        """
        type_prod = produit_id[0]
        volume = int(produit_id[1:])
        
        alternatives = self._rechercher_alternatives(
            stock, type_prod, volume, produit_id
        )
        alternatives_triees = self._trier_alternatives(alternatives)
        
        return self._formater_reponse(
            produit_id, type_prod, alternatives_triees
        )
    
    def _rechercher_alternatives(self, stock, type_prod: str,
                                volume: int, produit_id: str) -> List:
        """Recherche alternatives disponibles"""
        alternatives = []
        for pid, qte in stock.compteur.items():
            if self._est_alternative_valide(pid, type_prod, qte):
                alt = self._creer_alternative(pid, volume, qte)
                alternatives.append(alt)
        return alternatives
    
    def _est_alternative_valide(self, pid: str, 
                               type_prod: str, qte: int) -> bool:
        """Vérifie si produit est alternative valide"""
        return pid[0] == type_prod and qte > 0
    
    def _creer_alternative(self, pid: str, 
                          volume: int, qte: int) -> Dict:
        """Crée dictionnaire alternative"""
        vol_alt = int(pid[1:])
        ecart = abs(vol_alt - volume)
        return {
            'id': pid,
            'volume': vol_alt,
            'ecart': ecart,
            'quantite': qte
        }
    
    def _trier_alternatives(self, alternatives: List) -> List:
        """Trie par proximité volume"""
        return sorted(alternatives, key=lambda alt: alt['ecart'])
    
    def _formater_reponse(self, produit_id: str, 
                         type_prod: str, alternatives: List) -> str:
        """Formate réponse substitution"""
        if alternatives:
            return self._formater_avec_alternatives(
                produit_id, alternatives
            )
        
        return self._formater_sans_alternatives(
            produit_id, type_prod
        )
    
    def _formater_avec_alternatives(self, produit_id: str,
                                   alternatives: List) -> str:
        """Formate message avec alternatives"""
        lignes = [
            f"\n🔄 SUBSTITUTION pour {produit_id}",
            "   Alternatives (par préférence):"
        ]
        
        for rang, alt in enumerate(alternatives[:3], 1):
            ligne_alt = self._formater_alternative(rang, alt)
            lignes.append(ligne_alt)
        
        lignes.append(f"   → Recommandation: {alternatives[0]['id']}")
        return "\n".join(lignes)
    
    def _formater_alternative(self, rang: int, alt: Dict) -> str:
        """Formate ligne alternative"""
        return (f"   {rang}. {alt['id']} "
               f"(vol={alt['volume']}, écart={alt['ecart']}, "
               f"stock={alt['quantite']})")
    
    def _formater_sans_alternatives(self, produit_id: str,
                                   type_prod: str) -> str:
        """Formate message sans alternatives"""
        return (f"\n❌ SUBSTITUTION impossible pour {produit_id}\n"
               f"   Aucun produit type '{type_prod}' disponible")


class ModeReactif:
    """
    MODE 2 : Gestion RÉACTIVE
    VA: Traite ruptures effectives
    """
    
    def __init__(self, min_delai: float = 2, mode_delai: float = 4,
                 max_delai: float = 7):
        """Initialise mode réactif"""
        self.backorder = StrategieBackorder(
            min_delai, mode_delai, max_delai
        )
        self.substitution = StrategieSubstitution()
        self._afficher_initialisation()
    
    def _afficher_initialisation(self) -> None:
        """Affiche paramètres initialisation"""
        print("⚡ MODE 2 (RÉACTIF) initialisé:")
        print("   Stratégie 2.1: Backorder (Triangulaire)")
        print("   Stratégie 2.2: Substitution")
    
    def traiter_rupture(self, produit_id: str, stock,
                       preference: str = 'auto') -> str:
        """
        Traite rupture selon stratégie
        VA: Solution immédiate à rupture
        """
        self._afficher_entete(produit_id)
        
        if preference == 'auto':
            return self._choix_automatique(produit_id, stock)
        elif preference == 'backorder':
            return self.backorder.traiter(produit_id)
        else:
            return self.substitution.traiter(produit_id, stock)
    
    def _afficher_entete(self, produit_id: str) -> None:
        """Affiche entête mode réactif"""
        print(f"\n{'='*50}")
        print(f"MODE 2 (RÉACTIF) - Rupture {produit_id}")
        print(f"{'='*50}")
    
    def _choix_automatique(self, produit_id: str, stock) -> str:
        """Choix automatique stratégie"""
        if self._substituts_disponibles(produit_id, stock):
            print("Stratégie: SUBSTITUTION (substituts dispo)")
            return self.substitution.traiter(produit_id, stock)
        else:
            print("Stratégie: BACKORDER (pas de substituts)")
            return self.backorder.traiter(produit_id)
    
    def _substituts_disponibles(self, produit_id: str, stock) -> bool:
        """Vérifie disponibilité substituts"""
        type_prod = produit_id[0]
        for pid, qte in stock.compteur.items():
            if pid[0] == type_prod and qte > 0 and pid != produit_id:
                return True
        return False


# ============================================================================
# GESTIONNAIRE DES 2 MODES
# ============================================================================

class GestionnaireRuptures:
    """
    Orchestre les 2 MODES
    VA: Coordination Prédictif + Réactif
    """
    
    def __init__(self, lambda_demande: float = 4.5,
                 niveau_service: float = 0.95,
                 parametres_delai: Dict = None):
        """Initialise gestionnaire avec 2 modes"""
        if parametres_delai is None:
            parametres_delai = {
                'min_delai': 2,
                'mode_delai': 4,
                'max_delai': 7
            }
        
        self._afficher_entete()
        
        self.mode_predictif = ModePredictif(
            lambda_demande, niveau_service
        )
        
        print()
        
        self.mode_reactif = ModeReactif(
            parametres_delai['min_delai'],
            parametres_delai['mode_delai'],
            parametres_delai['max_delai']
        )
        
        self._afficher_confirmation()
    
    @staticmethod
    def _afficher_entete() -> None:
        """Affiche entête initialisation"""
        print("\n" + "="*60)
        print("GESTIONNAIRE DES 2 MODES".center(60))
        print("="*60 + "\n")
    
    @staticmethod
    def _afficher_confirmation() -> None:
        """Affiche confirmation initialisation"""
        print("\n✓ Les 2 modes opérationnels\n")


# ============================================================================
# CLASSES DE BASE
# ============================================================================

class Produit:
    """
    Représente un produit en stock
    VA: Encapsule données avec horodatage FIFO
    """
    
    def __init__(self, type_prod: str, volume: int):
        """Initialise produit"""
        self.type = type_prod
        self.volume = volume
        self.id = f"{type_prod}{volume}"
        self.date_ajout = datetime.now()
    
    def __repr__(self) -> str:
        """Représentation lisible"""
        temps = self.date_ajout.strftime('%H:%M:%S')
        return f"{self.id}({temps})"


class Alarme:
    """
    Représente une alerte de rupture
    VA: Traçabilité avec analyse prédictive
    """
    
    def __init__(self, produit_id: str, 
                 analyse_predictive: Dict = None):
        """Initialise alarme"""
        self.produit_id = produit_id
        self.timestamp = datetime.now()
        self.traitee = False
        self.analyse = analyse_predictive or {}
    
    def __repr__(self) -> str:
        """Représentation lisible"""
        statut = "✓" if self.traitee else "⚠"
        temps = self.timestamp.strftime('%d/%m %H:%M')
        msg = f"{statut} {self.produit_id} ({temps})"
        
        if 'probabilite_rupture' in self.analyse:
            proba = self.analyse['probabilite_rupture']
            msg += f" Risque:{proba:.0%}"
        
        if 'niveau_urgence' in self.analyse:
            msg += f" [{self.analyse['niveau_urgence']}]"
        
        return msg
    
    def marquer_traitee(self) -> None:
        """Marque alarme comme traitée"""
        self.traitee = True


class GestionStock:
    """
    Gère stock de produits en FIFO
    VA: Centralise inventaire avec traçabilité
    """
    
    def __init__(self):
        """Initialise stock vide"""
        self.produits = deque()
        self.compteur = {}
    
    def ajouter_produit(self, type_prod: str, volume: int) -> Produit:
        """Ajoute produit au stock (FIFO)"""
        produit = Produit(type_prod, volume)
        self.produits.append(produit)
        self._maj_compteur(produit.id, 1)
        return produit
    
    def ajouter_batch(self, chaine: str) -> List[Produit]:
        """Ajoute plusieurs produits via chaîne"""
        items = [item.strip() for item in chaine.split(',')]
        produits_ajoutes = []
        
        for item in items:
            if len(item) >= 2:
                produit = self._creer_produit_depuis_item(item)
                produits_ajoutes.append(produit)
        
        return produits_ajoutes
    
    def _creer_produit_depuis_item(self, item: str) -> Produit:
        """Crée produit depuis item texte"""
        type_prod = item[0]
        volume = int(item[1:])
        return self.ajouter_produit(type_prod, volume)
    
    def retirer_produit(self, produit_id: str) -> Optional[Produit]:
        """Retire plus ancien produit (FIFO)"""
        for index_prod, produit in enumerate(self.produits):
            if produit.id == produit_id:
                return self._extraire_produit(index_prod, produit_id)
        return None
    
    def _extraire_produit(self, index: int, produit_id: str) -> Produit:
        """Extrait produit de la file"""
        produit = self.produits[index]
        del self.produits[index]
        self._maj_compteur(produit_id, -1)
        return produit
    
    def get_quantite(self, produit_id: str) -> int:
        """Retourne quantité en stock"""
        return self.compteur.get(produit_id, 0)
    
    def _maj_compteur(self, produit_id: str, delta: int) -> None:
        """Met à jour compteur"""
        if produit_id not in self.compteur:
            self.compteur[produit_id] = 0
        self.compteur[produit_id] += delta
    
    def afficher_stock(self) -> str:
        """Affichage formaté du stock"""
        lignes = ["=" * 50, "ÉTAT DU STOCK", "=" * 50]
        
        for prod_id in sorted(self.compteur.keys()):
            qte = self.compteur[prod_id]
            lignes.append(f"  {prod_id}: {qte} unités")
        
        return "\n".join(lignes)


class GestionAlarmes:
    """
    Gère alarmes de rupture (max 3)
    VA: Traitement chronologique FIFO
    """
    
    CAPACITE_MAX = 3
    
    def __init__(self):
        """Initialise système alarmes"""
        self.alarmes = [None] * self.CAPACITE_MAX
    
    def ajouter_alarme(self, produit_id: str, 
                      analyse: Dict = None) -> bool:
        """Ajoute alarme avec analyse"""
        for index_slot in range(self.CAPACITE_MAX):
            if self.alarmes[index_slot] is None:
                self.alarmes[index_slot] = Alarme(produit_id, analyse)
                return True
        return False
    
    def est_plein(self) -> bool:
        """Vérifie saturation"""
        return all(alarme is not None for alarme in self.alarmes)
    
    def print_alarmes(self) -> str:
        """Affiche alarmes par ordre chronologique"""
        alarmes_actives = self._extraire_alarmes_actives()
        alarmes_triees = self._trier_par_timestamp(alarmes_actives)
        
        return self._formater_affichage(alarmes_triees)
    
    def _extraire_alarmes_actives(self) -> List:
        """Extrait alarmes non nulles"""
        return [alarme for alarme in self.alarmes 
                if alarme is not None]
    
    def _trier_par_timestamp(self, alarmes: List) -> List:
        """Trie alarmes par timestamp"""
        return sorted(alarmes, key=lambda alarme: alarme.timestamp)
    
    def _formater_affichage(self, alarmes_triees: List) -> str:
        """Formate affichage alarmes"""
        lignes = ["=" * 50, "ALARMES (ordre chronologique)", "=" * 50]
        
        for rang, alarme in enumerate(alarmes_triees, 1):
            lignes.append(f"{rang}. {alarme}")
        
        places_libres = self.CAPACITE_MAX - len(alarmes_triees)
        lignes.append(f"\nPlaces libres: {places_libres}/3")
        
        return "\n".join(lignes)
    
    def traiter_plus_ancienne(self) -> Optional[Alarme]:
        """Traite alarme la plus ancienne (FIFO)"""
        alarme_min = None
        index_min = -1
        
        for index_slot, alarme in enumerate(self.alarmes):
            if self._doit_traiter(alarme, alarme_min):
                alarme_min = alarme
                index_min = index_slot
        
        return self._finaliser_traitement(alarme_min, index_min)
    
    def _doit_traiter(self, alarme: Optional[Alarme],
                     alarme_min: Optional[Alarme]) -> bool:
        """Vérifie si alarme doit être traitée"""
        if alarme is None or alarme.traitee:
            return False
        if alarme_min is None:
            return True
        return alarme.timestamp < alarme_min.timestamp
    
    def _finaliser_traitement(self, alarme: Optional[Alarme],
                             index: int) -> Optional[Alarme]:
        """Finalise traitement alarme"""
        if alarme:
            alarme.marquer_traitee()
            self.alarmes[index] = None
        return alarme


class Colis:
    """
    Représente colis avec empilement
    VA: Pile LIFO avec tri volume
    """
    
    def __init__(self):
        """Initialise colis vide"""
        self.pile = []
    
    def empiler(self, produit: Produit) -> None:
        """Ajoute produit en haut"""
        self.pile.append(produit)
    
    def afficher(self) -> str:
        """Affichage visuel du colis"""
        if not self.pile:
            return "Colis vide"
        
        lignes = ["=" * 50, "COLIS (dessus → bas)", "=" * 50]
        
        for rang, produit in enumerate(reversed(self.pile), 1):
            lignes.append(f"{rang}. {produit} [Vol: {produit.volume}]")
        
        return "\n".join(lignes)


class GestionnaireColis:
    """
    Gère création et assemblage colis
    VA: Orchestration retrait + empilement
    """
    
    def __init__(self, stock: GestionStock):
        """Initialise avec référence stock"""
        self.stock = stock
    
    def creer_colis(self, chaine_ids: str) -> Optional[Colis]:
        """Crée colis avec tri automatique"""
        ids = [pid.strip() for pid in chaine_ids.split(',')]
        produits = self._retirer_produits(ids)
        
        if not produits:
            return None
        
        return self._assembler_colis(produits)
    
    def verifier_disponibilite(self, chaine_ids: str) -> bool:
        """
        Vérifie si tous les produits sont disponibles
        VA: Validation avant création colis
        """
        ids = [pid.strip() for pid in chaine_ids.split(',')]
        
        for prod_id in ids:
            if self.stock.get_quantite(prod_id) == 0:
                return False
        
        return True
    
    def _retirer_produits(self, ids: List[str]) -> List[Produit]:
        """Retire produits du stock"""
        produits = []
        
        for prod_id in ids:
            produit = self.stock.retirer_produit(prod_id)
            if produit:
                produits.append(produit)
            else:
                print(f"⚠ Produit {prod_id} indisponible")
        
        return produits
    
    def _assembler_colis(self, produits: List[Produit]) -> Colis:
        """Assemble colis avec tri volume"""
        colis = Colis()
        produits_tries = sorted(
            produits, 
            key=lambda prod: prod.volume, 
            reverse=True
        )
        
        for produit in produits_tries:
            colis.empiler(produit)
        
        return colis


# ============================================================================
# SYSTÈME PRINCIPAL
# ============================================================================

class SystemeGestionStock:
    """
    Système principal avec 2 MODES
    VA: Orchestration complète
    """
    
    def __init__(self, lambda_demande: float = 4.5,
                 niveau_service: float = 0.95):
        """Initialise système avec 2 modes"""
        self._afficher_entete()
        self._initialiser_composants()
        self._initialiser_gestionnaire_ruptures(
            lambda_demande, niveau_service
        )
        self._charger_stock_initial()
    
    def _afficher_entete(self) -> None:
        """Affiche entête système"""
        print("\n" + "="*60)
        print("SYSTÈME GESTION STOCK v3.0".center(60))
        print("Architecture 2 MODES".center(60))
        print("="*60 + "\n")
    
    def _initialiser_composants(self) -> None:
        """Initialise composants de base"""
        self.stock = GestionStock()
        self.alarmes = GestionAlarmes()
        self.gestionnaire_colis = GestionnaireColis(self.stock)
    
    def _initialiser_gestionnaire_ruptures(self, lambda_d: float,
                                          niveau: float) -> None:
        """Initialise gestionnaire des 2 modes"""
        parametres_delai = {
            'min_delai': 2,
            'mode_delai': 4,
            'max_delai': 7
        }
        
        self.gestionnaire_ruptures = GestionnaireRuptures(
            lambda_demande=lambda_d,
            niveau_service=niveau,
            parametres_delai=parametres_delai
        )
    
    def _charger_stock_initial(self) -> None:
        """Charge stock initial"""
        stock_initial = "A1, A1, A2, A3, B1, B2, B2, B3, C1, C2"
        self.stock.ajouter_batch(stock_initial)
        print("✓ Stock initial chargé\n")
    
    def appliquer_mode_predictif(self) -> None:
        """Applique MODE 1 (PRÉDICTIF)"""
        self._afficher_entete_mode1()
        
        for prod_id, qte in self.stock.compteur.items():
            self._analyser_produit(prod_id, qte)
    
    def _afficher_entete_mode1(self) -> None:
        """Affiche entête MODE 1"""
        print("\n" + "█"*60)
        print("MODE 1 : ANALYSE PRÉDICTIVE (Poisson)".center(60))
        print("█"*60 + "\n")
    
    def _analyser_produit(self, prod_id: str, qte: int) -> None:
        """Analyse un produit avec mode prédictif"""
        analyse = self.gestionnaire_ruptures.mode_predictif.analyser_stock(
            prod_id, qte
        )
        
        if analyse['besoin_alarme']:
            self._traiter_alarme_predictive(prod_id, qte, analyse)
    
    def _traiter_alarme_predictive(self, prod_id: str, 
                                   qte: int, analyse: Dict) -> None:
        """Traite alarme prédictive"""
        proba = analyse['probabilite_rupture']
        urgence = analyse['niveau_urgence']
        
        print(f"🔮 {prod_id}: {qte} unités "
              f"(Risque: {proba:.0%}, Urgence: {urgence})")
        
        if not self.alarmes.est_plein():
            self.alarmes.ajouter_alarme(prod_id, analyse)
            print(f"   → Alarme préventive créée")
        else:
            self._gerer_saturation_alarmes()
    
    def _gerer_saturation_alarmes(self) -> None:
        """Gère saturation système alarmes"""
        print(f"   ⚠️  Système alarmes saturé")
        print("   Traitement alarme la plus ancienne...")
        alarme = self.alarmes.traiter_plus_ancienne()
        if alarme:
            print(f"   ✓ Alarme {alarme.produit_id} traitée")
    
    def appliquer_mode_reactif(self, produit_id: str) -> None:
        """Applique MODE 2 (RÉACTIF)"""
        resultat = self.gestionnaire_ruptures.mode_reactif.traiter_rupture(
            produit_id, self.stock, preference='auto'
        )
        print(resultat)
    
    def menu_principal(self) -> None:
        """Interface console interactive"""
        while True:
            self._afficher_menu()
            choix = input("\nChoix: ").strip()
            
            if not self._traiter_choix(choix):
                break
    
    def _afficher_menu(self) -> None:
        """Affiche menu principal"""
        print("\n" + "=" * 60)
        print("SYSTÈME GESTION STOCK v3.0".center(60))
        print("=" * 60)
        print("1. Ajouter produits")
        print("2. Créer colis")
        print("3. Afficher stock")
        print("4. Afficher alarmes")
        print("5. MODE 1: Analyse prédictive (Poisson)")
        print("6. MODE 2: Traiter rupture (Réactif)")
        print("7. Quitter")
    
    def _traiter_choix(self, choix: str) -> bool:
        """Traite choix menu (retourne False si quitter)"""
        if choix == "1":
            self._menu_ajout()
        elif choix == "2":
            self._menu_colis()
        elif choix == "3":
            print(self.stock.afficher_stock())
        elif choix == "4":
            print(self.alarmes.print_alarmes())
        elif choix == "5":
            self.appliquer_mode_predictif()
        elif choix == "6":
            self._menu_mode_reactif()
        elif choix == "7":
            print("Au revoir!")
            return False
        return True
    
    def _menu_ajout(self) -> None:
        """Menu ajout produits"""
        print("\nFormat: A1, B2, C3 (séparés par virgules)")
        chaine = input("Produits à ajouter: ").strip()
        if chaine:
            produits = self.stock.ajouter_batch(chaine)
            print(f"✓ {len(produits)} produits ajoutés")
    
    def _menu_colis(self) -> None:
        """Menu création colis"""
        print("\nFormat: A1, B2, C3 (séparés par virgules)")
        chaine = input("Produits pour colis: ").strip()
        if chaine:
            colis = self.gestionnaire_colis.creer_colis(chaine)
            if colis:
                print(colis.afficher())
    
    def _menu_mode_reactif(self) -> None:
        """Menu mode réactif"""
        prod_id = input("ID produit en rupture: ").strip()
        self.appliquer_mode_reactif(prod_id)


# ============================================================================
# POINT D'ENTRÉE
# ============================================================================

def main():
    """Point d'entrée principal du programme"""
    systeme = SystemeGestionStock(
        lambda_demande=4.5,
        niveau_service=0.95
    )
    systeme.menu_principal()


if __name__ == "__main__":
    main()
