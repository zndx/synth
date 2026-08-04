@tier-0
Feature: Configuration single source of truth
  The HOCON config is the only config entry point, and synth honors its
  claims in the shared-host port lattice.

  Scenario: The engine claims the synth lattice port
    Given the base configuration is loaded
    Then the engine gRPC port is 50351
    And the qdrant HTTP and gRPC ports differ
