import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Alert,
  Modal,
  TextInput,
  ScrollView,
  ActivityIndicator,
  Dimensions,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import MapView, { Marker, PROVIDER_DEFAULT } from 'react-native-maps';
import * as Location from 'expo-location';
import { Ionicons } from '@expo/vector-icons';
import { useAuthStore } from '../../src/store/authStore';
import { missionAPI, userAPI } from '../../src/services/api';
import { Mission, User, MissionUrgency, UserType } from '../../src/types';

const { width, height } = Dimensions.get('window');

export default function Home() {
  const { user, updateUser } = useAuthStore();
  const [location, setLocation] = useState<Location.LocationObject | null>(null);
  const [missions, setMissions] = useState<Mission[]>([]);
  const [helpers, setHelpers] = useState<User[]>([]);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [loading, setLoading] = useState(true);
  
  // Form state
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('');
  const [urgency, setUrgency] = useState<MissionUrgency>(MissionUrgency.STANDARD);
  const [price, setPrice] = useState('');
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    getLocation();
    loadData();
  }, []);

  const getLocation = async () => {
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        Alert.alert('Permission refusée', 'L\'accès à la localisation est nécessaire');
        return;
      }

      const loc = await Location.getCurrentPositionAsync({});
      setLocation(loc);
      
      // Update user location
      await userAPI.updateLocation(loc.coords.latitude, loc.coords.longitude);
    } catch (error) {
      console.error('Location error:', error);
    }
  };

  const loadData = async () => {
    try {
      setLoading(true);
      const [missionsData, helpersData] = await Promise.all([
        missionAPI.getAll(),
        userAPI.getHelpers(),
      ]);
      setMissions(missionsData.filter(m => m.status === 'pending'));
      setHelpers(helpersData);
    } catch (error) {
      console.error('Load data error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateMission = async () => {
    if (!title || !description || !category || !price) {
      Alert.alert('Erreur', 'Veuillez remplir tous les champs');
      return;
    }

    if (!location) {
      Alert.alert('Erreur', 'Localisation non disponible');
      return;
    }

    setCreating(true);
    try {
      await missionAPI.create({
        title,
        description,
        category,
        urgency,
        location: {
          lat: location.coords.latitude,
          lng: location.coords.longitude,
        },
        price_offered: parseFloat(price),
      });
      
      Alert.alert('Succès', 'Mission créée avec succès');
      setShowCreateModal(false);
      resetForm();
      loadData();
    } catch (error: any) {
      Alert.alert('Erreur', error.response?.data?.detail || 'Erreur de création');
    } finally {
      setCreating(false);
    }
  };

  const resetForm = () => {
    setTitle('');
    setDescription('');
    setCategory('');
    setUrgency(MissionUrgency.STANDARD);
    setPrice('');
  };

  const toggleAvailability = async () => {
    try {
      await updateUser({ is_available: !user?.is_available });
    } catch (error) {
      Alert.alert('Erreur', 'Impossible de mettre à jour la disponibilité');
    }
  };

  if (loading || !location) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#4CAF50" />
        <Text style={styles.loadingText}>Chargement de la carte...</Text>
      </View>
    );
  }

  const isHelper = user?.user_type === UserType.HELPER || user?.user_type === UserType.BOTH;
  const canCreateMission = user?.user_type === UserType.SEEKER || user?.user_type === UserType.BOTH;

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>ANAM</Text>
        {isHelper && (
          <TouchableOpacity
            style={[
              styles.availabilityButton,
              user?.is_available && styles.availabilityButtonActive,
            ]}
            onPress={toggleAvailability}
          >
            <Ionicons
              name={user?.is_available ? 'checkmark-circle' : 'close-circle'}
              size={20}
              color="#fff"
            />
            <Text style={styles.availabilityButtonText}>
              {user?.is_available ? 'Disponible' : 'Indisponible'}
            </Text>
          </TouchableOpacity>
        )}
      </View>

      <View style={styles.mapContainer}>
        <MapView
          style={styles.map}
          provider={PROVIDER_DEFAULT}
          initialRegion={{
            latitude: location.coords.latitude,
            longitude: location.coords.longitude,
            latitudeDelta: 0.0922,
            longitudeDelta: 0.0421,
          }}
          showsUserLocation
          showsMyLocationButton
        >
          {/* Mission markers */}
          {missions.map((mission) => (
            <Marker
              key={mission.id}
              coordinate={{
                latitude: mission.location.lat,
                longitude: mission.location.lng,
              }}
              title={mission.title}
              description={`${mission.price_offered} FCFA - ${mission.urgency}`}
            >
              <View style={styles.missionMarker}>
                <Ionicons name="alert-circle" size={32} color="#FF5722" />
              </View>
            </Marker>
          ))}

          {/* Helper markers */}
          {helpers.map((helper) => (
            helper.location && (
              <Marker
                key={helper.id}
                coordinate={{
                  latitude: helper.location.lat,
                  longitude: helper.location.lng,
                }}
                title={helper.name}
                description={`Rating: ${helper.rating.toFixed(1)} ⭐`}
              >
                <View style={styles.helperMarker}>
                  <Ionicons name="person" size={24} color="#4CAF50" />
                </View>
              </Marker>
            )
          ))}
        </MapView>
      </View>

      <View style={styles.statsContainer}>
        <View style={styles.statItem}>
          <Ionicons name="alert-circle" size={24} color="#FF5722" />
          <Text style={styles.statNumber}>{missions.length}</Text>
          <Text style={styles.statLabel}>Missions</Text>
        </View>
        <View style={styles.statItem}>
          <Ionicons name="people" size={24} color="#4CAF50" />
          <Text style={styles.statNumber}>{helpers.length}</Text>
          <Text style={styles.statLabel}>Helpers</Text>
        </View>
      </View>

      {canCreateMission && (
        <TouchableOpacity
          style={styles.fab}
          onPress={() => setShowCreateModal(true)}
        >
          <Ionicons name="add" size={32} color="#fff" />
        </TouchableOpacity>
      )}

      {/* Create Mission Modal */}
      <Modal
        visible={showCreateModal}
        animationType="slide"
        transparent={true}
        onRequestClose={() => setShowCreateModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Nouvelle mission</Text>
              <TouchableOpacity onPress={() => setShowCreateModal(false)}>
                <Ionicons name="close" size={28} color="#333" />
              </TouchableOpacity>
            </View>

            <ScrollView style={styles.modalForm}>
              <View style={styles.inputContainer}>
                <Text style={styles.label}>Titre</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Ex: Besoin d'aide pour déménagement"
                  value={title}
                  onChangeText={setTitle}
                />
              </View>

              <View style={styles.inputContainer}>
                <Text style={styles.label}>Description</Text>
                <TextInput
                  style={[styles.input, styles.textArea]}
                  placeholder="Décrivez votre besoin..."
                  value={description}
                  onChangeText={setDescription}
                  multiline
                  numberOfLines={4}
                />
              </View>

              <View style={styles.inputContainer}>
                <Text style={styles.label}>Catégorie</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Ex: Transport, Livraison, Aide à domicile"
                  value={category}
                  onChangeText={setCategory}
                />
              </View>

              <View style={styles.inputContainer}>
                <Text style={styles.label}>Urgence</Text>
                <View style={styles.urgencyContainer}>
                  <TouchableOpacity
                    style={[
                      styles.urgencyButton,
                      urgency === MissionUrgency.STANDARD && styles.urgencyButtonActive,
                    ]}
                    onPress={() => setUrgency(MissionUrgency.STANDARD)}
                  >
                    <Text
                      style={[
                        styles.urgencyText,
                        urgency === MissionUrgency.STANDARD && styles.urgencyTextActive,
                      ]}
                    >
                      Standard
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[
                      styles.urgencyButton,
                      urgency === MissionUrgency.EXPRESS && styles.urgencyButtonActive,
                    ]}
                    onPress={() => setUrgency(MissionUrgency.EXPRESS)}
                  >
                    <Text
                      style={[
                        styles.urgencyText,
                        urgency === MissionUrgency.EXPRESS && styles.urgencyTextActive,
                      ]}
                    >
                      Express
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[
                      styles.urgencyButton,
                      urgency === MissionUrgency.URGENT && styles.urgencyButtonActive,
                    ]}
                    onPress={() => setUrgency(MissionUrgency.URGENT)}
                  >
                    <Text
                      style={[
                        styles.urgencyText,
                        urgency === MissionUrgency.URGENT && styles.urgencyTextActive,
                      ]}
                    >
                      Urgent
                    </Text>
                  </TouchableOpacity>
                </View>
              </View>

              <View style={styles.inputContainer}>
                <Text style={styles.label}>Prix offert (FCFA)</Text>
                <TextInput
                  style={styles.input}
                  placeholder="1000"
                  value={price}
                  onChangeText={setPrice}
                  keyboardType="numeric"
                />
              </View>

              <TouchableOpacity
                style={styles.createButton}
                onPress={handleCreateMission}
                disabled={creating}
              >
                {creating ? (
                  <ActivityIndicator color="#fff" />
                ) : (
                  <Text style={styles.createButtonText}>Créer la mission</Text>
                )}
              </TouchableOpacity>
            </ScrollView>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#fff',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: '#666',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#eee',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  availabilityButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: '#999',
    gap: 8,
  },
  availabilityButtonActive: {
    backgroundColor: '#4CAF50',
  },
  availabilityButtonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  mapContainer: {
    flex: 1,
  },
  map: {
    width: '100%',
    height: '100%',
  },
  missionMarker: {
    width: 40,
    height: 40,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: 20,
    borderWidth: 2,
    borderColor: '#FF5722',
  },
  helperMarker: {
    width: 40,
    height: 40,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: 20,
    borderWidth: 2,
    borderColor: '#4CAF50',
  },
  statsContainer: {
    flexDirection: 'row',
    padding: 16,
    backgroundColor: '#fff',
    borderTopWidth: 1,
    borderTopColor: '#eee',
    gap: 16,
  },
  statItem: {
    flex: 1,
    alignItems: 'center',
    padding: 12,
    backgroundColor: '#f5f5f5',
    borderRadius: 12,
  },
  statNumber: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
    marginTop: 4,
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 2,
  },
  fab: {
    position: 'absolute',
    right: 20,
    bottom: 100,
    width: 64,
    height: 64,
    borderRadius: 32,
    backgroundColor: '#4CAF50',
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 8,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: '#fff',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    maxHeight: height * 0.85,
    paddingTop: 20,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 24,
    paddingBottom: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#eee',
  },
  modalTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
  },
  modalForm: {
    padding: 24,
  },
  inputContainer: {
    marginBottom: 20,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  input: {
    height: 56,
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 12,
    paddingHorizontal: 16,
    fontSize: 16,
  },
  textArea: {
    height: 120,
    paddingTop: 16,
    textAlignVertical: 'top',
  },
  urgencyContainer: {
    flexDirection: 'row',
    gap: 8,
  },
  urgencyButton: {
    flex: 1,
    height: 48,
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  urgencyButtonActive: {
    backgroundColor: '#4CAF50',
    borderColor: '#4CAF50',
  },
  urgencyText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '500',
  },
  urgencyTextActive: {
    color: '#fff',
  },
  createButton: {
    height: 56,
    backgroundColor: '#4CAF50',
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 8,
  },
  createButtonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '600',
  },
});