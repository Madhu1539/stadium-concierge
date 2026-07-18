import { useState, useEffect, useCallback, useRef } from 'react';
import { getDensity, getAdvisories, getForecast, getZoneHistory, simulateTick, generateAdvisories } from '../api/crowdApi';

/**
 * Custom hook for managing crowd density data, advisories, forecasts, and simulation.
 */
export function useCrowdData() {
  const [densityData, setDensityData] = useState([]);
  const [advisories, setAdvisories] = useState([]);
  const [forecast, setForecast] = useState(null);
  const [selectedZone, setSelectedZone] = useState(null);
  const [zoneHistory, setZoneHistory] = useState([]);
  const [zoneForecast, setZoneForecast] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [simTick, setSimTick] = useState(0);
  const [lastUpdated, setLastUpdated] = useState(null);
  const intervalRef = useRef(null);

  // Fetch current density data
  const refreshDensity = useCallback(async () => {
    try {
      const data = await getDensity();
      setDensityData(data.readings || []);
      setLastUpdated(data.timestamp || new Date().toISOString());
    } catch (err) {
      console.error('Failed to fetch density:', err);
    }
  }, []);

  // Fetch advisories
  const refreshAdvisories = useCallback(async () => {
    try {
      const data = await getAdvisories();
      setAdvisories(data.advisories || []);
    } catch (err) {
      console.error('Failed to fetch advisories:', err);
    }
  }, []);

  // Fetch forecast
  const refreshForecast = useCallback(async (horizon = 30) => {
    try {
      const data = await getForecast(horizon);
      setForecast(data);
    } catch (err) {
      console.error('Failed to fetch forecast:', err);
    }
  }, []);

  // Fetch zone history (for sparklines)
  const fetchZoneHistory = useCallback(async (zoneId) => {
    try {
      const data = await getZoneHistory(zoneId);
      setZoneHistory(data.readings || []);
    } catch (err) {
      console.error('Failed to fetch zone history:', err);
    }
  }, []);

  // Fetch zone-specific forecast points
  const fetchZoneForecast = useCallback(async (zoneName) => {
    try {
      const data = await getForecast(30);
      const zf = (data.forecasts || []).find(f => f.zone_name === zoneName);
      setZoneForecast(zf?.points || []);
    } catch (err) {
      console.error('Failed to fetch zone forecast:', err);
      setZoneForecast([]);
    }
  }, []);

  // Select a zone
  const selectZone = useCallback((zone) => {
    setSelectedZone(zone);
    if (zone) {
      fetchZoneHistory(zone.zone_id);
      fetchZoneForecast(zone.zone_name);
    } else {
      setZoneForecast([]);
    }
  }, [fetchZoneHistory, fetchZoneForecast]);

  // Advance simulation
  const advanceSimulation = useCallback(async () => {
    try {
      const result = await simulateTick();
      setSimTick(result.tick);
      // Refresh data after simulation tick
      await Promise.all([refreshDensity(), refreshAdvisories()]);
    } catch (err) {
      console.error('Simulation tick failed:', err);
    }
  }, [refreshDensity, refreshAdvisories]);

  // Trigger advisory generation
  const triggerAdvisories = useCallback(async () => {
    try {
      const result = await generateAdvisories();
      setAdvisories(result.advisories || []);
    } catch (err) {
      console.error('Advisory generation failed:', err);
    }
  }, []);

  // Initial load
  useEffect(() => {
    async function load() {
      setIsLoading(true);
      await Promise.all([refreshDensity(), refreshAdvisories(), refreshForecast()]);
      setIsLoading(false);
    }
    load();
  }, [refreshDensity, refreshAdvisories, refreshForecast]);

  // Auto-refresh every 10s
  useEffect(() => {
    intervalRef.current = setInterval(() => {
      refreshDensity();
      refreshAdvisories();
    }, 10000);

    return () => clearInterval(intervalRef.current);
  }, [refreshDensity, refreshAdvisories]);

  // Refresh zone history + forecast when selected zone changes or sim advances
  useEffect(() => {
    if (selectedZone) {
      fetchZoneHistory(selectedZone.zone_id);
      fetchZoneForecast(selectedZone.zone_name);
    }
  }, [selectedZone, fetchZoneHistory, fetchZoneForecast, simTick]);

  return {
    densityData,
    advisories,
    forecast,
    selectedZone,
    selectZone,
    zoneHistory,
    zoneForecast,
    isLoading,
    simTick,
    lastUpdated,
    advanceSimulation,
    triggerAdvisories,
    refreshForecast,
  };
}
